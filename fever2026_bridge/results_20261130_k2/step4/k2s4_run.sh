#!/usr/bin/env bash
# K2 step 4: build inputs for the contrast + original claims (CPU, KG once), then predict with the
# FEVER checkpoint (92.60 test) and the P2 bridge5 seed-57 checkpoint (95.34 test). Inference only.
set -u
B=~/duyanh_bridge; O=$B/out/k2_step4; R=/home/namnx/namnx/vault/cts_nambuw/runnable
PY=$R/.venv_fever_l40s/bin/python
cd $B/code
ts() { date '+%F %T'; }
avail=$(awk '/MemAvailable/{print int($2/1048576)}' /proc/meminfo)
echo "[$(ts)] MemAvailable ${avail} GiB"
[ "$avail" -lt 16 ] && { echo "less than 16 GiB available, not starting"; exit 3; }
( echo 1000 > /proc/self/oom_score_adj; ulimit -v $((15 * 1024 * 1024))
  exec nice -n 19 $PY k2_make_inputs.py --kg $B/data/dbpedia_2015_undirected_light.pickle --runnable $R \
    --claims $O/k2_step4_claims.pkl --out-dir $O ) || { echo "[$(ts)] input build failed"; exit 4; }
$PY build_injected.py --factkg $O/k2_step4_claims.pkl --subgraphs $O/subgraphs_one_hop_k2.pkl --source bridges \
  --source-file $O/bridges_k2.pkl --groups all --max-paths 5 --output $O/inj_bridge5_k2.pkl || exit 5
# sanity inputs: the 130 original claims with the STORED dev inputs (rows of the official files)
$PY - <<'P'
import pickle, pandas as pd
O = "/home/namnx/duyanh_bridge/out/k2_step4"
meta = pickle.load(open(f"{O}/k2_step4_meta.pkl", "rb"))
claims = pickle.load(open(f"{O}/k2_step4_claims.pkl", "rb"))
orig = [m for m in meta if m["role"] == "original"]
pickle.dump({m["claim"]: claims[m["claim"]] for m in orig}, open(f"{O}/orig_claims.pkl", "wb"))
idx = [m["dev_index"] for m in orig]
for src, dst in [("/home/namnx/namnx/vault/cts_nambuw/runnable/data/subgraphs/subgraphs_one_hop_val.pkl", "orig_stored_onehop.pkl"),
                 ("/home/namnx/duyanh_bridge/out/inj_bridge5_val.pkl", "orig_stored_inj.pkl")]:
    df = pd.read_pickle(src).iloc[idx].reset_index(drop=True)
    df.to_pickle(f"{O}/{dst}")
print("sanity inputs:", len(idx))
P
free=$(nvidia-smi --query-gpu=memory.free --format=csv,noheader,nounits -i 0 | tr -d ' ')
echo "[$(ts)] GPU free ${free} MiB"
[ "$free" -lt 2048 ] && { echo "not enough GPU memory"; exit 6; }
pred() {  # name factkg subgraphs checkpoint cache
  CUDA_VISIBLE_DEVICES=0 HF_HUB_OFFLINE=1 $PY fever_predict.py --factkg "$2" --subgraphs "$3" --checkpoint "$4" \
    --cache-dir "$5" --output-dir "$O/pred_$1" --batch-size 8 2>&1 | grep -E "^accuracy|^  [a-z-]+ +[0-9]"
  echo "[$(ts)] done $1"
}
pred fever_k2      $O/k2_step4_claims.pkl $O/subgraphs_one_hop_k2.pkl $R/models/bert-base-uncased.pth $R/cache
pred p2s57_k2      $O/k2_step4_claims.pkl $O/inj_bridge5_k2.pkl       $B/p2_bridge5/runnable/models/bert-base-uncased.pth $B/p2_bridge5/runnable/cache
pred fever_orig_stored $O/orig_claims.pkl $O/orig_stored_onehop.pkl  $R/models/bert-base-uncased.pth $R/cache
pred p2s57_orig_stored $O/orig_claims.pkl $O/orig_stored_inj.pkl     $B/p2_bridge5/runnable/models/bert-base-uncased.pth $B/p2_bridge5/runnable/cache
echo "[$(ts)] step4 done"
