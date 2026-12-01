#!/usr/bin/env bash
# 1/12: FEVER baseline (onehop input), original code (SCHED_FIX=0, FP32, batch 4, LR 5e-6, 10 epochs), seeds 43 then 44.
# Same recipe as P2 seeds 43/44, only the input differs. Each waits for >= 8 GB free GPU memory (3 checks),
# trains, then predicts test and dev with the best-dev checkpoint.
cd "$(dirname "$0")"
for s in 43 44; do
  v=fever_s$s
  SEED=$s VARIANT=$v INPUT_VARIANT=onehop SCHED_FIX=0 N_EPOCHS=10 ./wait_and_run_seed.sh
  if [ -e "p2_$v/runnable/models/bert-base-uncased.pth" ]; then
    VARIANT=$v INPUT_VARIANT=onehop ./run_p2.sh evaltest >> "logs/p2_${v}_eval.log" 2>&1
    VARIANT=$v INPUT_VARIANT=onehop ./run_p2.sh eval     >> "logs/p2_${v}_eval.log" 2>&1
  fi
  echo "[$(date "+%F %T")] $v finished" >> logs/fever_seeds_chain.log
done
echo "[$(date "+%F %T")] fever_seeds_chain done" >> logs/fever_seeds_chain.log
