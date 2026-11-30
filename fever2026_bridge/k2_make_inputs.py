"""K2 step 4: model inputs for the contrast claims, built exactly like the FactKG inputs.

For every claim of a FactKG-format pickle (claim -> record with Entity_set):
  * one-hop subgraph : upstream retrieve_subgraphs.KnowledgeGraph.get_one_hop_subgraph (all relations
                       of each entity), walked with upstream kg.KG.search -> DataFrame (subgraph, walked),
                       the format of subgraphs_one_hop_{split}.pkl. KG.search picks the `walkable`
                       end nodes with random.choice, so the seed is fixed here; the stored FactKG
                       files were made with an unknown random state.
  * bridges          : bridge_retrieval.process_claim with its default options (same as bridges_dev.pkl).
The KG is loaded once. Then run build_injected.py on the two outputs for the P2 input.

  python k2_make_inputs.py --kg KG.pickle --runnable RUNNABLE --claims k2_step4_claims.pkl --out-dir OUT
"""
from __future__ import annotations

import argparse
import random
import sys
import time
from argparse import Namespace
from pathlib import Path

import pandas as pd

from bridge_retrieval import process_claim
from common import read_pickle, write_pickle


def one_hop_subgraph(kg, entity_list):
    """Verbatim logic of upstream KnowledgeGraph.get_one_hop_subgraph (without its spacy/nltk imports)."""
    subgraph = {}
    for entity in entity_list:
        subgraph[entity] = []
        if kg.get(entity) is None:
            continue
        for relation, _ in kg[entity].items():
            subgraph[entity].append([relation])
    return subgraph


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--kg", required=True)
    ap.add_argument("--runnable", required=True, help="upstream FEVER code dir (for kg.py)")
    ap.add_argument("--claims", required=True)
    ap.add_argument("--out-dir", required=True)
    ap.add_argument("--seed", type=int, default=0)
    args = ap.parse_args()
    sys.path.insert(0, args.runnable)
    from kg import KG  # upstream walker, unchanged

    out = Path(args.out_dir)
    out.mkdir(parents=True, exist_ok=True)
    claims = read_pickle(args.claims)
    t0 = time.time()
    kg = read_pickle(args.kg)
    print(f"KG loaded: {len(kg)} entities in {time.time() - t0:.0f}s", flush=True)

    random.seed(args.seed)
    walker = KG(kg)
    subgraphs = [one_hop_subgraph(kg, rec["Entity_set"]) for rec in claims.values()]
    walked = [walker.search(list(sg.keys()), sg) for sg in subgraphs]
    df = pd.DataFrame({"subgraph": subgraphs, "walked": walked})
    df.to_pickle(out / "subgraphs_one_hop_k2.pkl")
    print(f"one-hop subgraphs: {len(df)}", flush=True)

    opts = Namespace(max_degree=500_000, work_budget=2_000_000, three_hop="if-no-2hop", examples=3)
    bridges = {c: process_claim(kg, rec["Entity_set"], opts) for c, rec in claims.items()}
    write_pickle(bridges, out / "bridges_k2.pkl")
    print(f"bridges: {len(bridges)} claims in {time.time() - t0:.0f}s total", flush=True)


if __name__ == "__main__":
    main()
