"""Split the one-hop subgraph file built once for all FOLX claims into the per-split files upstream expects.

k2_make_inputs.py writes one DataFrame row per claim, in the order of the claims pickle it was given.
Upstream training matches rows to claims by position, so each split file must follow the order of
factkg_{train,dev,test}.pickle (written by folx_make_claims.py --split-dir). Output names follow upstream:
subgraphs_one_hop_{train,val,test}.pkl (dev -> val).

  python folx_split_inputs.py --all-claims folx_all.pkl --subgraphs subgraphs_one_hop_k2.pkl \
      --split-dir splits --out-dir inputs
"""
from __future__ import annotations

import argparse
from pathlib import Path

import pandas as pd

from common import read_pickle


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--all-claims", required=True)
    ap.add_argument("--subgraphs", required=True)
    ap.add_argument("--split-dir", required=True)
    ap.add_argument("--out-dir", required=True)
    args = ap.parse_args()

    claims = list(read_pickle(args.all_claims))
    df = pd.read_pickle(args.subgraphs)
    assert len(df) == len(claims), f"{len(df)} subgraph rows for {len(claims)} claims"
    pos = {c: i for i, c in enumerate(claims)}
    out = Path(args.out_dir)
    out.mkdir(parents=True, exist_ok=True)
    for split, name in (("train", "train"), ("dev", "val"), ("test", "test")):
        part = list(read_pickle(Path(args.split_dir) / f"factkg_{split}.pickle"))
        sub = df.iloc[[pos[c] for c in part]].reset_index(drop=True)
        sub.to_pickle(out / f"subgraphs_one_hop_{name}.pkl")
        print(f"{split}: {len(sub)} rows -> subgraphs_one_hop_{name}.pkl")


if __name__ == "__main__":
    main()
