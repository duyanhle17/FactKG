#!/usr/bin/env bash
# K5: P2 models on dev with bridge relations masked, and with no bridges (one-hop input only). Inference only.
set -u
cd ~/duyanh_bridge/code
PY=/home/namnx/namnx/vault/cts_nambuw/runnable/.venv_fever_l40s/bin/python
R=/home/namnx/namnx/vault/cts_nambuw/runnable
for m in bridge5 bridge5_s43 bridge5_fix_s57; do
  for v in relmask:../out/inj_bridge5relmask_val.pkl nobridge:$R/data/subgraphs/subgraphs_one_hop_val.pkl; do
    name=${v%%:*}; sub=${v#*:}; res=../out/k5_${m}_${name}_dev
    [ -e "$res/predictions.pkl" ] && { echo "skip $res"; continue; }
    free=$(nvidia-smi --query-gpu=memory.free --format=csv,noheader,nounits -i 0 | tr -d ' ')
    [ "$free" -lt 3000 ] && { echo "[$(date '+%F %T')] only ${free} MiB free, stop"; exit 3; }
    echo "[$(date '+%F %T')] $m $name (free ${free} MiB)"
    CUDA_VISIBLE_DEVICES=0 HF_HUB_OFFLINE=1 $PY fever_predict.py --factkg $R/data/factkg/factkg_dev.pickle \
      --subgraphs "$sub" --checkpoint ../p2_$m/runnable/models/bert-base-uncased.pth \
      --cache-dir ../p2_$m/runnable/cache --output-dir "$res" --batch-size 8 2>&1 | grep -E "^accuracy|^  [a-z-]+ +[0-9]"
  done
done
echo "[$(date '+%F %T')] k5 done"
