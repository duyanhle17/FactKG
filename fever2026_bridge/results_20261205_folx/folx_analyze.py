"""Fact-FOLX-KG (dev + test) with FactKG-trained checkpoints: does the FactKG connectivity artifact recur?

Decision rules written on 5/12 BEFORE any FOLX bridge or prediction was seen:
  * Artifact (L1). Among FOLX claims with >= 1 entity pair, accuracy of the 1-bit rule "all pairs linked
    within 2 hops => True": >= 85% -> the artifact recurs in a second KG dataset; <= 65% -> it is specific to
    FactKG's "outside 4 hops" substitution; in between -> partial. The same number is printed for FactKG test.
  * Models. Only reported, no threshold: FOLX has counting / comparison claims never seen in FactKG training,
    so low accuracy there is expected and is not evidence for H1. What matters is the gold-False accuracy on
    claims whose entities ARE linked (FactKG-like categories Quant_Free and FOL_Quant).

  python results_20261205_folx/folx_analyze.py --dir results_20261205_folx/out     (run from fever2026_bridge/)
"""
import argparse
import sys
from collections import defaultdict
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from common import label_of, load_factkg, read_pickle  # noqa: E402
from connectivity_probe import claim_features  # noqa: E402

R = Path(__file__).resolve().parents[1]
MODELS = ["fever", "fever_fix_s57", "p2_s57", "p2_s43", "p2_s44", "p2_fix_s57"]
CATS = ["Quant_Free", "FOL_Quant", "Counting_Quant", "Counting_Comparison", "Entity_Comparison"]


def rule_stats(name, items):
    """items: list of (gold, features). Prints linked rates by gold and rule accuracy on claims with pairs."""
    paired = [(g, f) for g, f in items if f["n_pairs"]]
    if not paired:
        print(f"  {name:22s} no claim with an entity pair")
        return
    lt = [f["all_within_2"] for g, f in paired if g == 1]
    lf = [f["all_within_2"] for g, f in paired if g == 0]
    acc = 100 * sum(int(f["all_within_2"]) == g for g, f in paired) / len(paired)
    pct = lambda v: 100 * sum(v) / len(v) if v else float("nan")  # noqa: E731
    print(f"  {name:22s} with pairs {len(paired):6d}/{len(items):6d} | linked<=2: True {pct(lt):5.1f}%  "
          f"False {pct(lf):5.1f}% | rule acc {acc:5.1f}")
    return acc


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--dir", required=True, help="folder with bridges_k2.pkl and pred_<model>/")
    args = ap.parse_args()
    D = Path(args.dir)
    claims = read_pickle(D.parent / "folx_claims.pkl")
    br = read_pickle(D / "bridges_k2.pkl")
    meta = [line.rstrip("\n").split("\t") for line in open(D.parent / "folx_meta.tsv", encoding="utf-8")][1:]
    meta = [dict(zip(["split", "id", "category", "gold", "tags", "claim"], r)) for r in meta]
    gold = {c: int(r["Label"][0]) for c, r in claims.items()}
    feat = {c: claim_features(br[c]) for c in claims}
    miss = {c for c in claims if br[c]["missing_in_kg"]}
    print(f"FOLX claims: {len(meta)}; with an entity missing from the FactKG KG: {len(miss)}")

    # 1. the artifact: is gold predictable from connectivity alone?
    print("\n== 1. Connectivity rule (pre-set: >= 85% -> artifact recurs; <= 65% -> FactKG-specific)")
    rows = load_factkg(str(R.parent / "fever2026_official/runnable/data/factkg/factkg_test.pickle"))
    fbr = read_pickle(str(R / "from_gpu03_20261124/out/bridges_test.pkl"))
    rule_stats("FactKG test (ref.)", [(label_of(r), claim_features(fbr[c])) for c, r in rows])
    for split in ("dev", "test"):
        ok = [m for m in meta if m["split"] == split and m["claim"] not in miss]
        acc = rule_stats(f"FOLX {split} all", [(gold[m["claim"]], feat[m["claim"]]) for m in ok])
        if split == "test" and acc is not None:
            verdict = "artifact recurs" if acc >= 85 else "FactKG-specific" if acc <= 65 else "partial"
            print(f"  -> pre-set verdict on FOLX test: {verdict}")
    for cat in CATS:
        ok = [m for m in meta if m["category"] == cat and m["claim"] not in miss]
        rule_stats(f"FOLX {cat}", [(gold[m["claim"]], feat[m["claim"]]) for m in ok])
    sub = [m for m in meta if "substitution" in m["tags"] and m["claim"] not in miss]
    rule_stats("FOLX 'substitution' tag", [(gold[m["claim"]], feat[m["claim"]]) for m in sub])
    # exploratory (added 8/12, after the results): Quant_Free split by connective. The "and" claims are built like
    # FactKG (WebNLG + entity replacement for REFUTED, FOLX paper 4.1.1); "or" claims need only one true disjunct.
    for form in ("and", "or", "negative"):
        qf = [m for m in meta if m["category"] == "Quant_Free" and m["claim"] not in miss]
        def form_of(m):
            t = claims[m["claim"]]["types"]
            return "or" if "or" in t else "negative" if "negative" in t else "and"
        rule_stats(f"Quant_Free '{form}'", [(gold[m["claim"]], feat[m["claim"]]) for m in qf if form_of(m) == form])

    # 2. FactKG-trained checkpoints
    P = {}
    for m in MODELS:
        f = D / f"pred_{m}" / "predictions.pkl"
        if f.exists():
            d = read_pickle(f)
            P[m] = {c: int(p) for c, p in zip(d["claim"], d["prediction"])}
    if not P:
        return
    ok = [m for m in meta if m["claim"] not in miss]
    print("\n== 2. FactKG checkpoints on FOLX (dev + test, no retraining); accuracy %")
    print(f"{'subset':44s} {'n':>5s} " + " ".join(f"{k[:13]:>13s}" for k in P))
    groups = defaultdict(list)
    for m in ok:
        f = feat[m["claim"]]
        linked = "linked" if f["n_pairs"] and f["all_within_2"] else "not linked" if f["n_pairs"] else "1 entity"
        groups[("all", "")].append(m)
        groups[(m["category"], "")].append(m)
        groups[(m["category"], f"gold {m['gold']}, {linked}")].append(m)
    for cat in ["all"] + CATS:
        keys = [k for k in groups if k[0] == cat]
        for k in sorted(keys, key=lambda k: k[1]):
            items = groups[k]
            if len(items) < 20:
                continue
            accs = [100 * sum(P[x][m["claim"]] == gold[m["claim"]] for m in items) / len(items) for x in P]
            print(f"{(k[0] + ' ' + k[1]).strip():44s} {len(items):5d} " + " ".join(f"{a:13.1f}" for a in accs))


if __name__ == "__main__":
    main()
