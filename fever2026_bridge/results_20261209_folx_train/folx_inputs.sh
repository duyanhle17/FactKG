#!/usr/bin/env bash
# 9/12: model inputs for training on Fact-FOLX-KG (train 31,491 / dev 6,106 / test 6,164 claims), GPU-03.
# One KG load for all 43,761 claims (k2_make_inputs.py: one-hop subgraphs + bridges), then split per
# upstream split and add bridges (P2 input). Same RAM guard as folx_run.sh: >= 16 GiB available twice.
# Writes $O/inputs.done when everything is in place; folx_train_chain.sh waits for that file.
set -u
B=~/duyanh_bridge; R=/home/namnx/namnx/vault/cts_nambuw/runnable; PY=$R/.venv_fever_l40s/bin/python
D=$B/data/folx; O=$B/out/folx_train; LOG=$B/logs/folx_inputs.log
ts() { date '+%F %T'; }
mkdir -p $O; cd $B/code
[ -f $O/inputs.done ] && { echo "[$(ts)] inputs already built" >> $LOG; exit 0; }
ok=0
for i in $(seq 1 1728); do  # every 5 min, at most 6 days
  avail=$(awk '/MemAvailable/{print int($2/1048576)}' /proc/meminfo)
  if [ "$avail" -ge 16 ]; then ok=$((ok+1)); else ok=0; fi
  # one line per hour while waiting, every line while counting up
  if [ "$ok" -gt 0 ] || [ $((i % 12)) = 1 ]; then echo "[$(ts)] MemAvailable ${avail} GiB ok=${ok}/2" >> $LOG; fi
  [ "$ok" -ge 2 ] && break
  sleep 300
done
[ "$ok" -ge 2 ] || { echo "[$(ts)] gave up waiting for RAM" >> $LOG; touch $O/inputs.failed; exit 3; }
( echo 1000 > /proc/self/oom_score_adj; ulimit -v $((16 * 1024 * 1024))
  exec nice -n 19 $PY k2_make_inputs.py --kg $B/data/dbpedia_2015_undirected_light.pickle --runnable $R \
    --claims $D/folx_all.pkl --out-dir $O ) >> $LOG 2>&1 || { echo "[$(ts)] KG step failed" >> $LOG; touch $O/inputs.failed; exit 4; }
$PY folx_split_inputs.py --all-claims $D/folx_all.pkl --subgraphs $O/subgraphs_one_hop_k2.pkl \
  --split-dir $D/splits --out-dir $O >> $LOG 2>&1 || { touch $O/inputs.failed; exit 5; }
for s in train:train val:dev test:test; do
  $PY build_injected.py --factkg $D/splits/factkg_${s#*:}.pickle --subgraphs $O/subgraphs_one_hop_${s%:*}.pkl \
    --source bridges --source-file $O/bridges_k2.pkl --groups all --max-paths 5 \
    --output $O/inj_bridge5_${s%:*}.pkl >> $LOG 2>&1 || { touch $O/inputs.failed; exit 6; }
done
touch $O/inputs.done
echo "[$(ts)] inputs done" >> $LOG
