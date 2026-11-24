
import copy
import os
import random
import time

import numpy as np
import torch

from constants import N_EARLY_STOP_DEFAULT
from utils import get_logger, save_model

logger = get_logger(__name__)

# Kaggle copy of the P2 train.py. Defaults reproduce the original exactly (FP32, scheduler stepped once per
# epoch as in upstream). Opt-in additions: fp16 autocast, per-batch scheduler stepping, a full resume
# checkpoint after every epoch, and a clean stop before a session time limit.


def _make_scaler(enabled):
    try:
        return torch.amp.GradScaler("cuda", enabled=enabled)
    except (AttributeError, TypeError):
        return torch.cuda.amp.GradScaler(enabled=enabled)


def run_epoch_simple(train, dataloader, optimizer, model, device, fp16=False, scaler=None, step_scheduler=None,
                     log_every=0):
    total_loss = 0
    total_correct = 0
    if train:
        model.train()
    else:
        model.eval()
    n_batches, seen, t_start = len(dataloader), 0, time.time()

    for i, inputs in enumerate(dataloader):
        batch = inputs.to(device)

        optimizer.zero_grad()
        with torch.autocast(device_type="cuda", dtype=torch.float16, enabled=fp16):
            outputs = model(**batch)
            loss = outputs.loss
        if train:
            if fp16:
                scaler.scale(loss).backward()
                scaler.step(optimizer)
                scaler.update()
            else:
                loss.backward()
                optimizer.step()
            if step_scheduler is not None:  # opt-in: per-batch schedule (upstream steps once per epoch)
                step_scheduler.step()

        total_loss += loss.item() * batch["input_ids"].size(0)
        probabilities = torch.softmax(outputs.logits.float(), dim=1)
        preds = torch.argmax(probabilities, dim=1)
        total_correct += (preds == batch["labels"]).sum().item()
        seen += batch["input_ids"].size(0)
        if log_every and (i + 1) % log_every == 0:  # opt-in progress line, logging only
            elapsed = time.time() - t_start
            eta_min = elapsed / (i + 1) * (n_batches - i - 1) / 60
            logger.info(f"[progress] {'train' if train else 'eval'} step {i + 1}/{n_batches} "
                        f"({100 * (i + 1) / n_batches:.0f}%) loss {total_loss / seen:.4f} "
                        f"acc {100 * total_correct / seen:.2f}% | {elapsed / 60:.1f} min, ETA {eta_min:.0f} min")
    return total_loss, total_correct


def run_epoch_qa_gnn(train, dataloader, optimizer, model, criterion, device):
    total_loss = 0
    total_correct = 0
    if train:
        model.train()
    else:
        model.eval()

    for inputs, data_graph, labels in dataloader:
        batch = inputs.to(device)
        data_graph = data_graph.to(device)
        labels = labels.to(device)

        optimizer.zero_grad()
        outputs = model(batch, data_graph)

        loss = criterion(outputs, labels)
        if train:
            loss.backward()
            optimizer.step()

        total_loss += loss.item() * batch["input_ids"].size(0)
        probabilities = torch.sigmoid(outputs)
        preds = (probabilities > 0.5).int()
        total_correct += (preds == labels).sum().item()
    return total_loss, total_correct


def _resume_path(model):
    return os.path.join("models", f"{model.name}_resume.pt")


def _save_resume(path, state):
    tmp = path + ".tmp"
    torch.save(state, tmp)
    os.replace(tmp, path)


def train(model, criterion, optimizer, qa_gnn, train_loader, val_loader=None, n_epochs=10, scheduler=None,
          n_early_stop=None, save_models=True, device=None, non_blocking=False, verbose=1,
          fp16=False, sched_per_step=False, resume=False, stop_after_hours=None, log_every=0):
    """
    Same contract as upstream `train`, plus:
        fp16 (bool): float16 autocast + GradScaler (BERT path only).
        sched_per_step (bool): step `scheduler` after every batch instead of once per epoch.
        resume (bool): continue from models/<name>_resume.pt if it exists.
        stop_after_hours (float): stop cleanly (history["paused"] = True) when the next epoch would end
            after this many hours; rerun with resume=True to continue.
    A full resume checkpoint (model, optimizer, scheduler, scaler, RNG, history, best model) is written
    after every epoch.
    """
    if n_early_stop is None:
        n_early_stop = N_EARLY_STOP_DEFAULT
    elif not n_early_stop:
        n_early_stop = n_epochs
    if device is None:
        device = torch.device("cuda:0" if torch.cuda.is_available() else "cpu")
    fp16 = bool(fp16) and device.type == "cuda" and not qa_gnn
    model = model.to(device, non_blocking=non_blocking)
    scaler = _make_scaler(fp16)
    train_class_loss_list = []  # Initialize training history variables
    train_class_accuracy_list = []
    val_class_loss_list = []  # These will remain empty if `val_loader` is None
    val_class_accuracy_list = []
    best_epoch_number = -1
    best_val_loss = np.inf
    best_val_accuracy = -1
    best_model = None  # This will only be saved if `val_loader` is not None
    n_stagnation = 0
    start_epoch = 0
    finished = False
    resume_file = _resume_path(model)

    if resume and os.path.isfile(resume_file):
        ck = torch.load(resume_file, map_location=device, weights_only=False)
        model.load_state_dict(ck["model"])
        optimizer.load_state_dict(ck["optimizer"])
        if scheduler is not None and ck["scheduler"] is not None:
            scheduler.load_state_dict(ck["scheduler"])
        if ck.get("scaler") is not None:
            scaler.load_state_dict(ck["scaler"])
        start_epoch = ck["epoch"]
        train_class_loss_list, train_class_accuracy_list = ck["train_loss"], ck["train_acc"]
        val_class_loss_list, val_class_accuracy_list = ck["val_loss"], ck["val_acc"]
        best_epoch_number, best_val_loss, best_val_accuracy = ck["best_epoch"], ck["best_val_loss"], ck["best_val_acc"]
        best_model, n_stagnation, finished = ck["best_model"], ck["n_stagnation"], ck["finished"]
        torch.set_rng_state(ck["rng_cpu"])
        if torch.cuda.is_available() and ck.get("rng_cuda") is not None:
            torch.cuda.set_rng_state_all(ck["rng_cuda"])
        np.random.set_state(ck["rng_np"])
        random.setstate(ck["rng_py"])
        logger.info(f"[resume] loaded {resume_file}: {start_epoch} epoch(s) done, best dev {best_val_accuracy:.4f} "
                    f"at epoch {best_epoch_number}, finished={finished}")
    elif resume:
        logger.info(f"[resume] no {resume_file}; starting from scratch")

    if verbose != 0:
        logger.info(f"Starting training with device {device}. fp16={fp16} sched_per_step={sched_per_step}")

    def snapshot(epoch_done, is_finished):
        return {"epoch": epoch_done, "finished": is_finished, "model": model.state_dict(),
                "optimizer": optimizer.state_dict(),
                "scheduler": scheduler.state_dict() if scheduler is not None else None,
                "scaler": scaler.state_dict() if fp16 else None,
                "train_loss": train_class_loss_list, "train_acc": train_class_accuracy_list,
                "val_loss": val_class_loss_list, "val_acc": val_class_accuracy_list,
                "best_epoch": best_epoch_number, "best_val_loss": best_val_loss, "best_val_acc": best_val_accuracy,
                "best_model": best_model, "n_stagnation": n_stagnation,
                "rng_cpu": torch.get_rng_state(),
                "rng_cuda": torch.cuda.get_rng_state_all() if torch.cuda.is_available() else None,
                "rng_np": np.random.get_state(), "rng_py": random.getstate()}

    session_start = time.time()
    paused = False
    epoch = start_epoch - 1
    for epoch in range(start_epoch, n_epochs if not finished else start_epoch):  # Train
        epoch_start = time.time()
        if qa_gnn:
            train_loss, train_correct = run_epoch_qa_gnn(
                train=True, dataloader=train_loader, optimizer=optimizer, model=model,
                criterion=criterion, device=device)
        else:
            train_loss, train_correct = run_epoch_simple(
                train=True, dataloader=train_loader, optimizer=optimizer, model=model, device=device,
                fp16=fp16, scaler=scaler, step_scheduler=scheduler if sched_per_step else None,
                log_every=log_every)
        average_train_loss = train_loss / len(train_loader.dataset)
        train_accuracy = 100 * train_correct / len(train_loader.dataset)
        train_class_loss_list.append(average_train_loss)
        train_class_accuracy_list.append(train_accuracy)

        stop_early = False
        if val_loader is not None:  # Eval
            with torch.no_grad():
                if qa_gnn:
                    val_loss, val_correct = run_epoch_qa_gnn(
                        train=False, dataloader=val_loader, optimizer=optimizer, model=model,
                        criterion=criterion, device=device)
                else:
                    val_loss, val_correct = run_epoch_simple(
                        train=False, dataloader=val_loader, optimizer=optimizer, model=model, device=device,
                        fp16=fp16)

                average_val_loss = val_loss / len(val_loader.dataset)
                val_accuracy = 100 * val_correct / len(val_loader.dataset)
                val_class_loss_list.append(average_val_loss)
                val_class_accuracy_list.append(val_accuracy)

                best_val_loss = min(best_val_loss, average_val_loss)
                if val_accuracy > best_val_accuracy:
                    best_epoch_number = epoch + 1
                    best_val_accuracy = val_accuracy
                    best_model = copy.deepcopy(model.state_dict())
                    # [p2-patch] save best checkpoint immediately
                    save_model(best_model, model.name)
                    with open('models/best_so_far.txt', 'w') as _f:
                        _f.write(f'epoch={best_epoch_number} dev_accuracy={best_val_accuracy:.4f}\n')
                    logger.info(f'[p2-patch] saved best checkpoint: epoch {best_epoch_number}, dev {best_val_accuracy:.4f}')
                    n_stagnation = 0
                else:
                    n_stagnation += 1
                if n_stagnation >= n_early_stop:
                    logger.info(f"Early stopping after {n_stagnation} rounds of no validation accuracy improvement.\n")
                    stop_early = True

        if stop_early:
            finished = True
            _save_resume(resume_file, snapshot(epoch + 1, True))
            break

        if scheduler is not None and not sched_per_step:
            scheduler.step()

        finished = epoch + 1 == n_epochs
        _save_resume(resume_file, snapshot(epoch + 1, finished))
        epoch_hours = (time.time() - epoch_start) / 3600
        logger.info(f"[resume] epoch {epoch + 1} took {epoch_hours:.2f} h; state saved to {resume_file}")

        if verbose != 0:
            message = f"Epoch [{epoch + 1} / {n_epochs}]\n"
            message += f"Train loss: {average_train_loss:.4f}, Train Accuracy: {train_accuracy:.4f}%\n"
            if val_loader is not None:
                message += f"Validation loss: {average_val_loss:.4f}, Validation Accuracy: {val_accuracy:.4f}%"
            message += "\n"
            if epoch + 1 == n_epochs:  # Last epoch
                logger.info(message)
            else:
                logger.debug(message)

        if (not finished and stop_after_hours is not None
                and (time.time() - session_start) / 3600 + epoch_hours > stop_after_hours):
            logger.info(f"[resume] stopping before the {stop_after_hours} h limit after epoch {epoch + 1}; "
                        f"rerun with --resume to continue")
            paused = True
            break

    history = {"train_class_loss": train_class_loss_list, "train_class_accuracy": train_class_accuracy_list,
               "val_class_loss": val_class_loss_list, "val_class_accuracy": val_class_accuracy_list,
               "best_epoch": best_epoch_number, "best_val_accuracy": best_val_accuracy,
               "best_val_loss": best_val_loss, "model_name": model.name, "paused": paused}

    models_dict = {"final_model": model}
    if val_loader is not None:
        models_dict["best_model_state_dict"] = best_model
        if save_models and not paused and best_model is not None:
            save_model(best_model, model.name)

    return history, models_dict
