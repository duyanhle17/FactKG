"""BD (BirthPlace/DeathPlace) results: FactKG-trained FEVER and P2 checkpoints on an independent false-but-linked set.

Decision rule written before seeing any prediction (same as K3, report 25/11): mean P2 accuracy on the FALSE BD
claims <= 60% -> H1 (relies on connectivity); >= 85% -> H2 (checks the relation); in between -> mixed.

  python results_20261201_bd/bd_analyze.py --dir results_20261201_bd/out     (run from fever2026_bridge/)
"""
import argparse
import statistics
import sys
from collections import Counter
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from common import read_pickle  # noqa: E402
from connectivity_probe import claim_features  # noqa: E402
from flip_compare import mcnemar_p  # noqa: E402

MODELS = ["fever", "fever_fix_s57", "p2_s57", "p2_s43", "p2_s44", "p2_fix_s57"]
P2_SEEDS = ["p2_s57", "p2_s43", "p2_s44"]


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--dir", required=True, help="folder with bd_claims.pkl, bridges_k2.pkl, pred_<model>/")
    args = ap.parse_args()
    D = Path(args.dir)
    claims = read_pickle(D / "bd_claims.pkl")
    br = read_pickle(D / "bridges_k2.pkl")
    meta = [line.rstrip("\n").split("\t") for line in open(D.parent / "bd_meta.tsv", encoding="utf-8")][1:]
    meta = [dict(zip(["file", "split", "gold", "relation", "person", "place", "claim"], r)) for r in meta]
    P = {}
    for m in MODELS:
        f = D / f"pred_{m}" / "predictions.pkl"
        if f.exists():
            d = read_pickle(f)
            P[m] = {c: int(p) for c, p in zip(d["claim"], d["prediction"])}
    gold = {c: int(r["Label"][0]) for c, r in claims.items()}

    # KG coverage and connectivity
    missing = [m for m in meta if br[m["claim"]]["missing_in_kg"]]
    ok = [m for m in meta if not br[m["claim"]]["missing_in_kg"]]
    print(f"BD claims: {len(meta)}; with an entity missing from the FactKG KG: {len(missing)} (excluded) -> {len(ok)} scored")
    direct_rel = Counter()
    for m in ok:
        for p in br[m["claim"]]["pairs"]:
            direct_rel.update(r.lstrip("~") for r in p["direct"])
    rule = {}
    for m in ok:
        f = claim_features(br[m["claim"]])
        rule[m["claim"]] = int(f["all_within_2"]) if f["n_pairs"] else 1
    for g in ("True", "False"):
        sub = [m for m in ok if m["gold"] == g]
        nd = sum(claim_features(br[m["claim"]])["all_direct"] for m in sub)
        n2 = sum(rule[m["claim"]] for m in sub)
        print(f"  gold {g:5s}: n={len(sub)}, person-place directly linked {nd} ({100*nd/len(sub):.1f}%), linked <=2 hops {n2}")
    print("  relations on the direct person-place edges:", direct_rel.most_common(6))
    P["RULE (linked => True)"] = rule

    def acc(p, items):
        return 100 * sum(p[m["claim"]] == gold[m["claim"]] for m in items) / len(items) if items else float("nan")

    subsets = {
        "all": ok,
        "gold True": [m for m in ok if m["gold"] == "True"],
        "gold False": [m for m in ok if m["gold"] == "False"],
        "False, birthPlace claim": [m for m in ok if m["gold"] == "False" and m["relation"] == "birthPlace"],
        "False, deathPlace claim": [m for m in ok if m["gold"] == "False" and m["relation"] == "deathPlace"],
        "Test split, gold False": [m for m in ok if m["gold"] == "False" and m["split"] == "Test"],
    }
    print(f"\n{'subset':26s} {'n':>4s} " + " ".join(f"{k[:14]:>14s}" for k in P))
    for name, items in subsets.items():
        print(f"{name:26s} {len(items):4d} " + " ".join(f"{acc(P[k], items):14.1f}" for k in P))

    false = subsets["gold False"]
    v = [acc(P[k], false) for k in P2_SEEDS if k in P]
    if len(v) == 3:
        mean, sd = statistics.mean(v), statistics.stdev(v)
        verdict = "H1 (relies on connectivity)" if mean <= 60 else "H2 (checks relations)" if mean >= 85 else "mixed"
        print(f"\nP2 (3 seeds) accuracy on FALSE BD claims: {mean:.1f} +- {sd:.1f} -> pre-set rule: {verdict}")
    if "fever" in P and "p2_s57" in P:
        a = sum(P["p2_s57"][m["claim"]] == gold[m["claim"]] != P["fever"][m["claim"]] for m in false)
        b = sum(P["fever"][m["claim"]] == gold[m["claim"]] != P["p2_s57"][m["claim"]] for m in false)
        print(f"McNemar on FALSE claims, P2 s57 vs FEVER: only P2 right {a}, only FEVER right {b}, p = {mcnemar_p(a, b):.3g}")
    # paired: the same person appears with a true and a swapped assertion
    pairs = Counter((m["person"], m["relation"]) for m in ok)
    print(f"\n(person, relation) appearing both as True and False: {sum(1 for k, n in pairs.items() if n > 1)}")


if __name__ == "__main__":
    main()
