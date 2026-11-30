#!/usr/bin/env bash
# Wait until GPU $GPU has >= NEED MiB free for 3 consecutive checks, then run `run_p2.sh train` once.
# Default: P2 bridge5 with another seed, original FEVER code (FP32, same hyper-parameters; only the seed differs).
#
#   cd ~/duyanh_bridge && SEED=43 setsid nohup ./wait_and_run_seed.sh > /dev/null 2>&1 < /dev/null &
#   tail -f logs/bridge5_s43_waiter.log
#
# Other runs: VARIANT / INPUT_VARIANT / SCHED_FIX / N_EPOCHS are passed to run_p2.sh, e.g. the fixed LR schedule:
#   SEED=57 VARIANT=bridge5_fix_s57 SCHED_FIX=1 N_EPOCHS=3 ./wait_and_run_seed.sh
#   SEED=57 VARIANT=fever_fix_s57 INPUT_VARIANT=onehop SCHED_FIX=1 N_EPOCHS=3 ./wait_and_run_seed.sh
#
# Exits after launching once, or after MAX_HOURS without enough free memory.
set -u
cd "$(dirname "$0")"
SEED=${SEED:?set SEED, e.g. SEED=43}
GPU=${GPU:-0}
VARIANT=${VARIANT:-bridge5_s${SEED}}
INPUT_VARIANT=${INPUT_VARIANT:-bridge5}
export SCHED_FIX=${SCHED_FIX:-0} N_EPOCHS=${N_EPOCHS:-10}
NEED=${NEED:-8000}          # MiB; run_p2.sh itself refuses to train below MIN_VRAM_MB=8000
EVERY=${EVERY:-300}         # seconds between checks
MAX_HOURS=${MAX_HOURS:-168}
LOG="logs/${VARIANT}_waiter.log"
mkdir -p logs
ts() { date '+%F %T'; }

LOCK="logs/${VARIANT}_waiter.lock"
if [ -f "$LOCK" ] && kill -0 "$(cat "$LOCK")" 2> /dev/null; then
  echo "[$(ts)] another waiter for ${VARIANT} is alive (pid $(cat "$LOCK")), exit" >> "$LOG"; exit 0
fi
if [ -e "p2_${VARIANT}/runnable/models/bert-base-uncased.pth" ]; then
  echo "[$(ts)] p2_${VARIANT} already has a trained model, exit" >> "$LOG"; exit 0
fi
echo $$ > "$LOCK"
trap 'rm -f "$LOCK"' EXIT
echo "[$(ts)] waiter pid $$ ${VARIANT} input=${INPUT_VARIANT} seed=${SEED} sched_fix=${SCHED_FIX} epochs=${N_EPOCHS}" \
     "gpu=${GPU} need=${NEED}MiB every=${EVERY}s max=${MAX_HOURS}h" >> "$LOG"

ok=0; start=$(date +%s); last=""
while :; do
  free=$(nvidia-smi --query-gpu=memory.free --format=csv,noheader,nounits -i "$GPU" | head -1 | tr -d ' ')
  if [ "${free:-0}" -ge "$NEED" ]; then ok=$((ok + 1)); else ok=0; fi
  state="free=${free}MiB ok=${ok}/3"
  # log every check while counting up, otherwise only once per hour to keep the log short
  if [ "$ok" -gt 0 ] || [ "$(date +%-M)" -lt $((EVERY / 60)) ] || [ -z "$last" ]; then echo "[$(ts)] $state" >> "$LOG"; fi
  last="$state"
  if [ "$ok" -ge 3 ]; then
    echo "[$(ts)] launching: VARIANT=${VARIANT} SEED=${SEED} INPUT_VARIANT=${INPUT_VARIANT} SCHED_FIX=${SCHED_FIX}" \
         "N_EPOCHS=${N_EPOCHS} ./run_p2.sh train" >> "$LOG"
    VARIANT="$VARIANT" SEED="$SEED" INPUT_VARIANT="$INPUT_VARIANT" GPU="$GPU" ./run_p2.sh train \
      > "logs/p2_${VARIANT}_run.log" 2>&1
    rc=$?   # capture before $(ts) runs, otherwise $? is date's exit code
    echo "[$(ts)] run_p2.sh exited with code $rc" >> "$LOG"
    exit "$rc"
  fi
  if [ $(( $(date +%s) - start )) -ge $(( MAX_HOURS * 3600 )) ]; then
    echo "[$(ts)] gave up after ${MAX_HOURS} h without ${NEED} MiB free" >> "$LOG"; exit 1
  fi
  sleep "$EVERY"
done
