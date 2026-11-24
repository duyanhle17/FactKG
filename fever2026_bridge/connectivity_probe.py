"""Connectivity-only baselines for FactKG (no model, no training, CPU only).

FactKG builds REFUTED claims by entity substitution with an entity "outside 4-hops
from all entities in C on DBpedia" (Kim et al., 2023, Sec. 3.1.1). If that leaks the
label, whether the claim entities are linked within 2 hops should predict the label.

Rules are frozen as of 23/11/2026 (first measured on dev). Run them on test ONCE,
without changing anything:

  RULE    : claim has >= 1 entity pair -> True iff every pair has a direct edge or
            a 2-hop bridge; single-entity claims -> True.
  RULE_NEG: RULE, flipped when the claim text has a negation word.
  HYBRID  : base-model prediction, replaced by RULE when the claim has >= 1 pair,
            no negation word, and not every pair is directly linked.
            Uses no FactKG type tags. 

Usage:
  python connectivity_probe.py --factkg factkg_test.pickle --bridges bridges_test.pkl \
      --base p0_fever_test/predictions.pkl [--compare p2_bridge5_test/predictions.pkl] \
      --output connectivity_test.json
"""
from __future__ import annotations

import argparse
import re

from common import GROUPS, five_group, label_of, load_factkg, read_pickle, write_json

NEG = re.compile(r"\b(not|never|no|n't|nor|neither|nobody|none)\b|n't", re.I)


def claim_features(entry):
    pairs = entry["pairs"]
    linked = [bool(p["direct"]) or p["n2"] > 0 for p in pairs]
    return {"n_pairs": len(pairs), "all_within_2": all(linked),
            "all_direct": bool(pairs) and all(p["direct"] for p in pairs)}


def accuracy(pred, gold, groups):
    out = {"overall": round(100 * sum(p == g for p, g in zip(pred, gold)) / len(gold), 2)}
    for name in GROUPS:
        idx = [i for i, g in enumerate(groups) if g == name]
        if idx:
            out[name] = round(100 * sum(pred[i] == gold[i] for i in idx) / len(idx), 2)
    return out


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--factkg", required=True)
    ap.add_argument("--bridges", required=True, help="bridge_retrieval.py merged output")
    ap.add_argument("--base", required=True, help="fever_predict.py predictions.pkl of the base model")
    ap.add_argument("--compare", default=None, help="optional second predictions.pkl (e.g. P2)")
    ap.add_argument("--output", required=True)
    args = ap.parse_args()

    rows = load_factkg(args.factkg)
    claims = [c for c, _ in rows]
    gold = [label_of(r) for _, r in rows]
    groups = [five_group(r["types"]) for _, r in rows]
    bridges = read_pickle(args.bridges)
    missing = [c for c in claims if c not in bridges]
    if missing:
        raise SystemExit(f"{len(missing)} claims have no bridge entry, e.g. {missing[0]!r}")
    base = read_pickle(args.base)
    if base["claim"] != claims:
        raise SystemExit("base predictions are not in factkg pickle order")

    rule, rule_neg, hybrid, used = [], [], [], 0
    for i, c in enumerate(claims):
        f = claim_features(bridges[c])
        r = int(f["all_within_2"]) if f["n_pairs"] else 1
        neg = bool(NEG.search(c))
        rule.append(r)
        rule_neg.append(1 - r if neg else r)
        use = f["n_pairs"] > 0 and not neg and not f["all_direct"]
        used += use
        hybrid.append(r if use else int(base["prediction"][i]))

    res = {"n": len(claims), "frozen_rules_version": "2026-11-23",
           "base": accuracy([int(p) for p in base["prediction"]], gold, groups),
           "RULE": accuracy(rule, gold, groups), "RULE_NEG": accuracy(rule_neg, gold, groups),
           "HYBRID": accuracy(hybrid, gold, groups),
           "hybrid_rule_coverage_pct": round(100 * used / len(claims), 1)}
    if args.compare:
        comp = read_pickle(args.compare)
        if comp["claim"] != claims:
            raise SystemExit("compare predictions are not in factkg pickle order")
        res["compare"] = accuracy([int(p) for p in comp["prediction"]], gold, groups)
        # multi-hop claims whose connectivity contradicts the label: the informative subset
        for name, want_link, want_label in [("mh_linked_but_false", 1, 0), ("mh_unlinked_but_true", 0, 1)]:
            idx = [i for i in range(len(claims)) if groups[i] == "multi-hop"
                   and rule[i] == want_link and gold[i] == want_label]
            if idx:
                res[name] = {"n": len(idx),
                             "base": round(100 * sum(int(base["prediction"][i]) == gold[i] for i in idx) / len(idx), 1),
                             "compare": round(100 * sum(int(comp["prediction"][i]) == gold[i] for i in idx) / len(idx), 1)}
    write_json(res, args.output)
    print({k: res[k] for k in ("base", "RULE", "HYBRID") } | ({"compare": res["compare"]} if args.compare else {}))


if __name__ == "__main__":
    main()
