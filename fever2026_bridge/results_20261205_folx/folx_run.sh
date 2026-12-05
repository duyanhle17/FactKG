#!/usr/bin/env bash
# Fact-FOLX-KG (dev+test, 12,277 claims) on GPU-03: wait for RAM, build FactKG-style inputs (one-hop + bridges, KG loaded once),
# then inference only with every FEVER / P2 checkpoint. Same guards as K2 step 4.
set -u
B=~/duyanh_bridge; O=$B/out/folx; R=/home/namnx/namnx/vault/cts_nambuw/runnable
PY=$R/.venv_fever_l40s/bin/python
ts() { date '+%F %T'; }
cd $B/code
# 1. wait until >= 16 GiB RAM is available for 2 checks in a row (every 5 min, at most 72 h)
ok=0
for i in $(seq 1 864); do
  avail=$(awk '/MemAvailable/{print int($2/1048576)}' /proc/meminfo)
  if [ "$avail" -ge 16 ]; then ok=$((ok+1)); else ok=0; fi
  echo "[$(ts)] MemAvailable ${avail} GiB ok=${ok}/2"
  [ "$ok" -ge 2 ] && break
  sleep 300
done
[ "$ok" -ge 2 ] || { echo "[$(ts)] gave up waiting for RAM"; exit 3; }
# 2. inputs (CPU)
( echo 1000 > /proc/self/oom_score_adj; ulimit -v $((15 * 1024 * 1024))
  exec nice -n 19 $PY k2_make_inputs.py --kg $B/data/dbpedia_2015_undirected_light.pickle --runnable $R \
    --claims $O/folx_claims.pkl --out-dir $O ) || { echo "[$(ts)] input build failed"; exit 4; }
$PY build_injected.py --factkg $O/folx_claims.pkl --subgraphs $O/subgraphs_one_hop_k2.pkl --source bridges \
  --source-file $O/bridges_k2.pkl --groups all --max-paths 5 --output $O/inj_bridge5_folx.pkl || exit 5
# 3. inference (GPU, ~1 GB each, a few seconds)
pred() {  # name subgraphs model_dir
  free=$(nvidia-smi --query-gpu=memory.free --format=csv,noheader,nounits -i 0 | tr -d ' ')
  [ "$free" -lt 2048 ] && { echo "[$(ts)] only ${free} MiB GPU free, skip $1"; return; }
  CUDA_VISIBLE_DEVICES=0 HF_HUB_OFFLINE=1 nice -n 19 $PY fever_predict.py --factkg $O/folx_claims.pkl --subgraphs "$2" \
    --checkpoint "$3/models/bert-base-uncased.pth" --cache-dir "$3/cache" --output-dir "$O/pred_$1" --batch-size 8 2>&1 \
    | grep -E "^accuracy"
  echo "[$(ts)] done $1"
}
pred fever          $O/subgraphs_one_hop_k2.pkl $R
pred fever_fix_s57  $O/subgraphs_one_hop_k2.pkl $B/p2_fever_fix_s57/runnable
pred p2_s57         $O/inj_bridge5_folx.pkl       $B/p2_bridge5/runnable
pred p2_s43         $O/inj_bridge5_folx.pkl       $B/p2_bridge5_s43/runnable
pred p2_s44         $O/inj_bridge5_folx.pkl       $B/p2_bridge5_s44/runnable
pred p2_fix_s57     $O/inj_bridge5_folx.pkl       $B/p2_bridge5_fix_s57/runnable
echo "[$(ts)] folx done"
