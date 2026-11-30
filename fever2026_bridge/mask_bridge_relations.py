"""K5: hide the relation names of the injected bridge paths, keep everything else.

build_injected.py puts the bridge paths FIRST in `connected`, in front of the unchanged
one-hop paths. Here the bridge part is found by comparing with the base one-hop pickle,
and every relation in those paths (odd positions: entity, rel, entity, rel, ...) is
replaced by MASK. Entities, path count, path order and the one-hop part stay the same,
so a trained P2 model sees "there is a path between these entities" but not which relation.

Decision rule fixed before running (report 25/11, K5): if P2's multi-hop dev accuracy drops
by < 3 points, P2 does not use the bridge relation names.

  python mask_bridge_relations.py --injected OUT/inj_bridge5_val.pkl \
      --base SUBGRAPHS/subgraphs_one_hop_val.pkl --output OUT/inj_bridge5relmask_val.pkl
"""
from __future__ import annotations

import argparse
from collections import Counter

import pandas as pd

from common import read_pickle, write_json, write_pickle


def as_strings(paths):
    return [[str(x) for x in p] for p in paths]


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--injected", required=True, help="build_injected.py output")
    ap.add_argument("--base", required=True, help="the one-hop subgraph pickle it was built from")
    ap.add_argument("--mask", default="[REL]")
    ap.add_argument("--output", required=True)
    args = ap.parse_args()

    inj, base = read_pickle(args.injected), read_pickle(args.base)
    if len(inj) != len(base):
        raise SystemExit("injected and base pickles differ in length")

    new_walked, stats = [], Counter()
    for i, (wi, wb) in enumerate(zip(inj["walked"], base["walked"])):
        conn, base_conn = list(wi["connected"]), list(wb["connected"])
        k = len(conn) - len(base_conn)
        if k < 0 or as_strings(conn[k:]) != as_strings(base_conn):
            raise SystemExit(f"row {i}: injected `connected` is not bridges + base paths")
        bridges = [[x if j % 2 == 0 else args.mask for j, x in enumerate(p)] for p in conn[:k]]
        stats["claims_with_bridges"] += bool(k)
        stats["bridges"] += k
        stats["relations_masked"] += sum(len(p) // 2 for p in conn[:k])
        new_walked.append({"connected": bridges + conn[k:], "walkable": list(wi["walkable"])})

    out = pd.DataFrame({"walked": new_walked})
    if "subgraph" in getattr(inj, "columns", []):
        out.insert(0, "subgraph", list(inj["subgraph"]))
    write_pickle(out, args.output)
    write_json(dict(stats) | {"args": vars(args)}, args.output + ".stats.json")
    print(dict(stats))


if __name__ == "__main__":
    main()
