"""K2 step 4 analysis: FEVER, P2 and the connectivity rule on the contrast set and its original claims.

Decision rule fixed before running (report 25/11, section 4; K3): P2 accuracy on the contrast
claims <= 60% -> H1 (relies on connectivity); >= 85% -> H2 (checks relations); in between ->
split by relation type. Results stay provisional until the human check of the contrast labels
(H3: >= 90% agreement).

  python k2_analyze.py --step4 results_20261130_k2/step4 \
      --dev-fever from_gpu03_20261124/out/p0_fever_dev/predictions.pkl \
      --dev-p2 from_gpu03_20261124/out/p2_bridge5_dev/predictions.pkl
"""
from __future__ import annotations

import argparse
from collections import defaultdict

from common import five_group, read_pickle
from connectivity_probe import claim_features
from flip_compare import mcnemar_p


def preds(path):
    d = read_pickle(path)
    return {c: int(p) for c, p in zip(d["claim"], d["prediction"])}


def acc(pred, items, gold):
    return 100 * sum(pred[m["claim"]] == gold for m in items) / len(items) if items else float("nan")


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--step4", required=True)
    ap.add_argument("--dev-fever", required=True, help="FEVER predictions on the full dev set (official inputs)")
    ap.add_argument("--dev-p2", required=True, help="P2 seed-57 predictions on the full dev set (official inputs)")
    args = ap.parse_args()
    S = args.step4.rstrip("/") + "/"
    meta = read_pickle(S + "k2_step4_meta.pkl")
    claims = read_pickle(S + "k2_step4_claims.pkl")
    bridges = read_pickle(S + "bridges_k2.pkl")
    P = {"FEVER": preds(S + "pred_fever_k2/predictions.pkl"), "P2 s57": preds(S + "pred_p2s57_k2/predictions.pkl")}
    rule = {}
    for c in claims:
        f = claim_features(bridges[c])
        rule[c] = int(f["all_within_2"]) if f["n_pairs"] else 1
    P["RULE (linked => True)"] = rule

    con = [m for m in meta if m["role"] == "contrast"]
    org = [m for m in meta if m["role"] == "original"]
    print(f"contrast claims (gold False): {len(con)}   original claims (gold True): {len(org)}\n")

    print("== Sanity: original claims, regenerated inputs vs official dev inputs")
    stored = {"FEVER": preds(S + "pred_fever_orig_stored/predictions.pkl"),
              "P2 s57": preds(S + "pred_p2s57_orig_stored/predictions.pkl")}
    dev = {"FEVER": preds(args.dev_fever), "P2 s57": preds(args.dev_p2)}
    for name in ("FEVER", "P2 s57"):
        same_dev = sum(stored[name][m["claim"]] == dev[name][m["claim"]] for m in org)
        same_regen = sum(stored[name][m["claim"]] == P[name][m["claim"]] for m in org)
        print(f"  {name:7s} official inputs: acc {acc(stored[name], org, 1):5.1f}  (= earlier dev run on {same_dev}/{len(org)})"
              f" | regenerated inputs: acc {acc(P[name], org, 1):5.1f}  (same prediction on {same_regen}/{len(org)})")

    print("\n== Contrast claims: accuracy (= share predicted False)")
    groups = {"all": con,
              "direct link (t' next to a)": [m for m in con if m["kind"] == "direct"],
              "2-hop link": [m for m in con if m["kind"] == "2hop"],
              "one-hop source": [m for m in con if five_group(claims[m["claim"]]["types"]) == "one-hop"],
              "conjunction source": [m for m in con if five_group(claims[m["claim"]]["types"]) == "conjunction"]}
    print(f"  {'subset':28s} {'n':>4s} " + " ".join(f"{k:>22s}" for k in P))
    for g, items in groups.items():
        print(f"  {g:28s} {len(items):4d} " + " ".join(f"{acc(p, items, 0):22.1f}" for p in P.values()))
    linked = sum(rule[m["claim"]] for m in con)
    print(f"  (connectivity rule sees a <=2-hop link for {linked}/{len(con)} contrast claims)")

    print("\n== Paired view: of the contrast claims whose original claim the model gets right,")
    print("   how many does it also reject?")
    for name in ("FEVER", "P2 s57"):
        ok = [m for m in con if P[name][m["orig_claim"]] == 1]
        print(f"  {name:7s} original right: {len(ok)}/{len(con)}; contrast also right: "
              f"{sum(P[name][m['claim']] == 0 for m in ok)} ({acc(P[name], ok, 0):.1f}%)")

    a = sum(P["P2 s57"][m["claim"]] == 0 and P["FEVER"][m["claim"]] == 1 for m in con)
    b = sum(P["P2 s57"][m["claim"]] == 1 and P["FEVER"][m["claim"]] == 0 for m in con)
    print(f"\n== McNemar P2 vs FEVER on contrast: only P2 right {a}, only FEVER right {b}, p = {mcnemar_p(a, b):.3g}")

    by_rel = defaultdict(list)
    for m in con:
        by_rel[m["relation"].lstrip("~")].append(m)
    print("\n== By relation of the original fact (n >= 5)")
    for rel, items in sorted(by_rel.items(), key=lambda kv: -len(kv[1])):
        if len(items) >= 5:
            print(f"  {rel:24s} n={len(items):3d}  FEVER {acc(P['FEVER'], items, 0):5.1f}  P2 {acc(P['P2 s57'], items, 0):5.1f}")

    p2 = acc(P["P2 s57"], con, 0)
    verdict = "H1 (relies on connectivity)" if p2 <= 60 else "H2 (checks relations)" if p2 >= 85 else "between: split by relation"
    print(f"\n== Pre-set rule: P2 contrast accuracy {p2:.1f}% -> {verdict}  [PROVISIONAL until the human check]")


if __name__ == "__main__":
    main()
