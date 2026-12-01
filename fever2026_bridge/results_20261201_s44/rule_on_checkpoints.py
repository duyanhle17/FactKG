"""Connectivity rule (frozen 23/11) applied on top of every checkpoint, plus model-vs-rule agreement on test.

HYBRID(X) = X's prediction, replaced by RULE on claims with >= 1 entity pair, no negation word and not all pairs
directly linked. No retraining. Shows how much of each model's accuracy the 1-bit rule already explains.

  python results_20261201_s44/rule_on_checkpoints.py      (run from fever2026_bridge/)
"""
import statistics
import sys
from pathlib import Path

R = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(R))
from common import five_group, label_of, load_factkg, read_pickle  # noqa: E402
from connectivity_probe import NEG, claim_features  # noqa: E402
from flip_compare import mcnemar_p  # noqa: E402

D = R.parent / "fever2026_official/runnable/data/factkg"
CFG = {
    "test": (D / "factkg_test.pickle", R / "from_gpu03_20261124/out/bridges_test.pkl", {
        "FEVER s57": "results_gpu01/out/p0_fever_test",
        "FEVER-fix s57": "results_20261128_fix_s57/p2_fever_fix_s57_test",
        "P2 s57": "results_20261117/gpu03/out/p2_bridge5_test",
        "P2 s43": "results_20261127_s43/p2_bridge5_s43_test",
        "P2 s44": "results_20261201_s44/p2_bridge5_s44_test",
        "P2-fix s57": "results_20261128_fix_s57/p2_bridge5_fix_s57_test"}),
    "dev": (D / "factkg_dev.pickle", R / "from_gpu03_20261124/out/bridges_dev.pkl", {
        "FEVER s57": "from_gpu03_20261124/out/p0_fever_dev",
        "FEVER-fix s57": "results_20261128_fix_s57/p2_fever_fix_s57_dev",
        "P2 s57": "from_gpu03_20261124/out/p2_bridge5_dev",
        "P2 s43": "results_20261127_s43/p2_bridge5_s43_dev",
        "P2 s44": "results_20261201_s44/p2_bridge5_s44_dev",
        "P2-fix s57": "results_20261128_fix_s57/p2_bridge5_fix_s57_dev"}),
}
GROUPS = ["one-hop", "multi-hop", "conjunction", "existence", "negation"]

for split, (fk, brf, models) in CFG.items():
    rows = load_factkg(str(fk))
    claims = [c for c, _ in rows]
    gold = [label_of(r) for _, r in rows]
    grp = [five_group(r["types"]) for _, r in rows]
    br = read_pickle(str(brf))
    rule, use = [], []
    for c in claims:
        f = claim_features(br[c])
        rule.append(int(f["all_within_2"]) if f["n_pairs"] else 1)
        use.append(f["n_pairs"] > 0 and not NEG.search(c) and not f["all_direct"])
    U = [i for i in range(len(claims)) if use[i]]
    idx = {g: [i for i in range(len(claims)) if grp[i] == g] for g in GROUPS}

    def acc(p, I):
        return 100 * sum(p[i] == gold[i] for i in I) / len(I)

    print(f"\n===== {split}: rule replaces the model on {len(U)}/{len(claims)} claims")
    print(f"{'base':14s} {'model':>7s} {'+rule':>7s} {'delta':>6s} {'p':>8s} | agree% | disagree: model/rule right"
          " | linked-but-False: model right")
    p2 = []
    lf = [i for i in U if rule[i] == 1 and gold[i] == 0]
    for name, folder in models.items():
        d = read_pickle(str(R / folder / "predictions.pkl"))
        assert list(d["claim"]) == claims
        p = [int(x) for x in d["prediction"]]
        h = [r if u else b for r, u, b in zip(rule, use, p)]
        allI = range(len(p))
        a = sum(h[i] == gold[i] != p[i] for i in allI)
        b = sum(p[i] == gold[i] != h[i] for i in allI)
        dis = [i for i in U if p[i] != rule[i]]
        print(f"{name:14s} {acc(p, allI):7.2f} {acc(h, allI):7.2f} {acc(h, allI) - acc(p, allI):+6.2f} {mcnemar_p(a, b):8.2g} |"
              f" {100 * (len(U) - len(dis)) / len(U):5.1f} | {sum(p[i] == gold[i] for i in dis):4d}/{sum(rule[i] == gold[i] for i in dis):4d}"
              f" | {sum(p[i] == 0 for i in lf)}/{len(lf)}")
        if name in ("P2 s57", "P2 s43", "P2 s44"):
            p2.append((acc(p, allI), acc(h, allI)))
    m0, m1 = [x for x, _ in p2], [y for _, y in p2]
    print(f"P2 3 seeds: {statistics.mean(m0):.2f} +- {statistics.stdev(m0):.2f} -> +rule "
          f"{statistics.mean(m1):.2f} +- {statistics.stdev(m1):.2f}")
