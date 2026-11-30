"""Patch a COPY of upstream train.py so the LR scheduler is stepped after every training batch.

Upstream `run_stuff.py` builds `get_linear_schedule_with_warmup(warmup=50, total=len(loader) * n_epochs)`,
which is defined in optimizer steps, but upstream `train.py` calls `scheduler.step()` once per epoch.
The LR is then 0 for the whole first epoch and reaches only (n_epochs - 1) / 50 of the nominal LR in
the last epoch (18% for 10 epochs). After this patch the schedule runs as intended: 50 warmup steps,
then linear decay to 0 at the end of training. Nothing else changes (BERT path only; QA-GNN untouched).

Only run this on a P2/experiment copy (run_p2.sh does it when SCHED_FIX=1), never on the baseline code.

  python patch_train_scheduler.py /path/to/copy/train.py
"""
import sys
from pathlib import Path

MARKER = "# [sched-fix]"
EDITS = [  # (old, new): each `old` must occur exactly once
    ("def run_epoch_simple(train, dataloader, optimizer, model, device):",
     "def run_epoch_simple(train, dataloader, optimizer, model, device, scheduler=None):  # [sched-fix]"),
    ("train=True, dataloader=train_loader, optimizer=optimizer, model=model, device=device)",
     "train=True, dataloader=train_loader, optimizer=optimizer, model=model, device=device,\n"
     "                scheduler=scheduler)  # [sched-fix] step the schedule every batch"),
]


def patch(text):
    if MARKER in text:
        return text, False
    for old, new in EDITS:
        if text.count(old) != 1:
            raise SystemExit(f"expected exactly one {old!r}, found {text.count(old)}; upstream train.py changed?")
        text = text.replace(old, new)
    lines = text.splitlines(keepends=True)

    # 1) step the scheduler right after optimizer.step() inside run_epoch_simple (first optimizer.step())
    start = next(i for i, l in enumerate(lines) if l.lstrip().startswith("def run_epoch_simple("))
    end = next(i for i in range(start + 1, len(lines)) if lines[i].startswith("def "))
    steps = [i for i in range(start, end) if lines[i].strip() == "optimizer.step()"]
    if len(steps) != 1:
        raise SystemExit(f"expected one optimizer.step() in run_epoch_simple, found {len(steps)}")
    i = steps[0]
    indent = lines[i][: len(lines[i]) - len(lines[i].lstrip())]
    eol = "\r\n" if lines[i].endswith("\r\n") else "\n"
    lines[i + 1:i + 1] = [f"{indent}if scheduler is not None:  {MARKER}{eol}", f"{indent}    scheduler.step(){eol}"]

    # 2) remove the once-per-epoch step in train()
    hits = [k for k in range(len(lines) - 1)
            if lines[k].strip() == "if scheduler is not None:" and lines[k + 1].strip() == "scheduler.step()"
            and k > end]
    if len(hits) != 1:
        raise SystemExit(f"expected one per-epoch scheduler.step() in train(), found {len(hits)}")
    k = hits[0]
    ind = lines[k][: len(lines[k]) - len(lines[k].lstrip())]
    eol = "\r\n" if lines[k].endswith("\r\n") else "\n"
    lines[k:k + 2] = [f"{ind}pass  {MARKER} scheduler is stepped per batch in run_epoch_simple{eol}"]
    return "".join(lines), True


if __name__ == "__main__":
    path = Path(sys.argv[1])
    new, changed = patch(path.read_text(encoding="utf-8"))
    if changed:
        path.write_text(new, encoding="utf-8")
    print(f"{path}: {'patched' if changed else 'already patched'}")
