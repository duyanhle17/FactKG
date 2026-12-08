#!/usr/bin/env bash
# 9/12: train on Fact-FOLX-KG, GPU-03. See PREREG.md.
# Default (user's request, 9/12): ONE run, P2 input (one-hop + 5 bridges), LR 2e-5, seed 57, max 10 epochs,
# best-dev checkpoint, early stop after 3 epochs without a dev gain (upstream default, as in all FactKG runs).
# Recipe: bert-base-uncased, batch 32, fp16 autocast, AdamW, linear schedule with 50 warmup steps stepped per
# batch (fixes the upstream per-epoch stepping). Code: upstream runnable + Kaggle run_stuff.py/train.py.
# More runs later: RUNS="folx onehop 2e-5 57;folx bridge5 2e-5 43" ./folx_train_chain.sh  (data input lr seed)
# Each trained model predicts FOLX dev + test, FactKG test and the K2 contrast set (fever_predict.py).
# Guards: train only with >= NEED MiB free GPU memory 3 checks in a row (one run uses ~10 GB);
# predictions need >= 4000 MiB. Other users' jobs are never touched.
set -u
B=~/duyanh_bridge; R=/home/namnx/namnx/vault/cts_nambuw/runnable; PY=$R/.venv_fever_l40s/bin/python
C=$B/code; DF=$B/data/folx/splits; O=$B/out/folx_train; P=$O/pred; LOG=$B/logs/folx_train_chain.log
NEED=${NEED:-16000}; BS=32; EP=${EP:-10}
RUNS=${RUNS:-folx bridge5 2e-5 57}
ts() { date '+%F %T'; }
log() { echo "[$(ts)] $*" >> $LOG; }
mkdir -p $P $B/logs
LOCK=$B/logs/folx_train_chain.lock
if [ -f $LOCK ] && kill -0 "$(cat $LOCK)" 2>/dev/null; then log "chain already running (pid $(cat $LOCK))"; exit 0; fi
echo $$ > $LOCK; trap 'rm -f $LOCK' EXIT

gpu_free() { nvidia-smi --query-gpu=memory.free --format=csv,noheader,nounits -i 0 | head -1 | tr -d ' '; }
wait_vram() {  # need_MiB; 3 checks in a row, every 60 s, at most 72 h
  local ok=0 i f
  for i in $(seq 1 4320); do
    f=$(gpu_free); if [ "${f:-0}" -ge "$1" ]; then ok=$((ok+1)); else ok=0; fi
    [ "$ok" -ge 3 ] && return 0
    [ $((i % 60)) = 1 ] && [ "$ok" = 0 ] && log "waiting for ${1} MiB GPU memory (free ${f})"
    sleep 60
  done
  log "gave up waiting for GPU memory"; return 1
}

sub_of() {  # data input split(train|val|test) -> subgraph pickle
  case "$1/$2" in
    folx/onehop)    echo $O/subgraphs_one_hop_$3.pkl ;;
    folx/bridge5)   echo $O/inj_bridge5_$3.pkl ;;
    factkg/onehop)  echo $R/data/subgraphs/subgraphs_one_hop_$3.pkl ;;
    factkg/bridge5) echo $B/out/inj_bridge5_$3.pkl ;;
  esac
}

train_one() {  # data input lr seed
  local data=$1 inp=$2 lr=$3 seed=$4 name="ft_$1_$2_lr$3_s$4_e$EP" W
  W=$B/$name/runnable
  [ -f $W/models/train.done ] && return 0
  [ -e $W/models/bert-base-uncased.pth ] && { log "STOP: $name has a checkpoint but no train.done; check by hand"; return 1; }
  wait_vram $NEED || return 1
  mkdir -p $W/models $W/results $W/data
  cp $R/*.py $W/; cp $B/kcode/run_stuff.py $B/kcode/train.py $W/
  if [ $data = folx ]; then ln -sfn $DF $W/data/factkg; else ln -sfn $R/data/factkg $W/data/factkg; fi
  ln -sfn $B/p2_bridge5/runnable/cache $W/cache   # read-only use of an existing copy of bert-base-uncased
  log "train $name (gpu free $(gpu_free) MiB)"
  ( cd $W && CUDA_VISIBLE_DEVICES=0 PYTORCH_CUDA_ALLOC_CONF=expandable_segments:True \
    FACTKG_SUBGRAPHS_TRAIN_PATH=$(sub_of $data $inp train) FACTKG_SUBGRAPHS_VAL_PATH=$(sub_of $data $inp val) \
    FACTKG_SUBGRAPHS_TEST_PATH=$(sub_of $data $inp test) \
    nice -n 10 $PY run_stuff.py $name --subgraph_type one_hop --subgraph_to_use walkable --batch_size $BS \
      --learning_rate $lr --n_epochs $EP --seed $seed --fp16 --sched_per_step --log_every 200 ) \
    > $B/logs/${name}_train.log 2>&1
  local rc=$?
  rm -f $W/models/*_resume.pt $W/models/*.tmp   # 1.3 GB each; the best checkpoint is kept
  if [ -f $W/models/bert-base-uncased.pth ] && [ -f $W/models/best_so_far.txt ]; then
    touch $W/models/train.done; log "done $name (rc $rc): $(cat $W/models/best_so_far.txt)"
  else
    log "FAILED $name (rc $rc), see logs/${name}_train.log"; return 1
  fi
}

predict_missing() {  # every trained model x every eval set whose inputs exist
  local W name set claims sub inp
  for W in $B/ft_*/runnable; do
    [ -f $W/models/train.done ] || continue
    name=$(basename $(dirname $W)); inp=onehop; case $name in *_bridge5_*) inp=bridge5 ;; esac
    for set in folx_dev folx_test factkg_test k2; do
      [ -f $P/$name/$set/predictions.pkl ] && continue
      case $set in
        folx_dev)    claims=$DF/factkg_dev.pickle;  sub=$(sub_of folx $inp val) ;;
        folx_test)   claims=$DF/factkg_test.pickle; sub=$(sub_of folx $inp test) ;;
        factkg_test) claims=$R/data/factkg/factkg_test.pickle; sub=$(sub_of factkg $inp test) ;;
        k2)          claims=$B/out/k2_step4/k2_step4_claims.pkl
                     if [ $inp = onehop ]; then sub=$B/out/k2_step4/subgraphs_one_hop_k2.pkl
                     else sub=$B/out/k2_step4/inj_bridge5_k2.pkl; fi ;;
      esac
      [ -f "$sub" ] || continue
      wait_vram 4000 || return 1
      rm -rf $P/$name/$set
      ( cd $C && CUDA_VISIBLE_DEVICES=0 HF_HUB_OFFLINE=1 nice -n 10 $PY fever_predict.py --factkg $claims \
          --subgraphs $sub --checkpoint $W/models/bert-base-uncased.pth --cache-dir $W/cache \
          --output-dir $P/$name/$set --batch-size 16 2>&1 | grep -E "^accuracy" ) > $P/${name}__$set.txt
      log "pred $name $set: $(cat $P/${name}__$set.txt)"
    done
  done
}

log "chain start (pid $$): EP=$EP RUNS=$RUNS"
IFS=';' read -ra JOBS <<< "$RUNS"
for job in "${JOBS[@]}"; do
  set -- $job
  if [ $1 = folx ]; then
    until [ -f $O/inputs.done ]; do
      [ -f $O/inputs.failed ] && { log "FOLX inputs failed; skip $job"; continue 2; }
      sleep 300
    done
  fi
  train_one $1 $2 $3 $4 && predict_missing
done
[ -f $O/inputs.done ] && predict_missing
log "chain done"
