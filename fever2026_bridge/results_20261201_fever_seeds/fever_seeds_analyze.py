"""FEVER baseline (onehop input, original code, FP32, batch 4, LR 5e-6, 10 epochs) over seeds 57/43/44, next to P2.

For every seed s: FEVER s, HYBRID(FEVER s) = FEVER s + connectivity rule (frozen 23/11), and P2 s.
Prints accuracy by FactKG group, mean +- sample std over seeds, and paired McNemar per seed:
P2 s vs FEVER s, HYBRID(FEVER s) vs P2 s, HYBRID(FEVER s) vs FEVER s. Seeds whose predictions are missing are skipped.

  python results_20261201_fever_seeds/fever_seeds_analyze.py      (run from fever2026_bridge/)
"""
import statistics
import sys
from pathlib import Path

R = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(R))
from common import five_group, label_of, load_factkg, read_pickle  # noqa: E402
from connectivity_probe import NEG, claim_features  # noqa: E402
from flip_compare import mcnemar_p  # noqa: E402

DATA = R.parent / "fever2026_official/runnable/data/factkg"
F = R / "results_20261201_fever_seeds"
SPLITS = {
    "test": dict(factkg=DATA / "factkg_test.pickle", bridges=R / "from_gpu03_20261124/out/bridges_test.pkl",
                 fever={57: R / "results_gpu01/out/p0_fever_test", 43: F / "p2_fever_s43_test",
                        44: F / "p2_fever_s44_test"},
                 p2={57: R / "results_20261117/gpu03/out/p2_bridge5_test", 43: R / "results_20261127_s43/p2_bridge5_s43_test",
                     44: R / "results_20261201_s44/p2_bridge5_s44_test"}),
    "dev": dict(factkg=DATA / "factkg_dev.pickle", bridges=R / "from_gpu03_20261124/out/bridges_dev.pkl",
                fever={57: R / "from_gpu03_20261124/out/p0_fever_dev", 43: F / "p2_fever_s43_dev",
                       44: F / "p2_fever_s44_dev"},
                p2={57: R / "from_gpu03_20261124/out/p2_bridge5_dev", 43: R / "results_20261127_s43/p2_bridge5_s43_dev",
                    44: R / "results_20261201_s44/p2_bridge5_s44_dev"}),
}
GROUPS = ["one-hop", "multi-hop", "conjunction", "existence", "negation"]


def ms(v):
    return f"{statistics.mean(v):6.2f} +- {statistics.stdev(v):.2f}" if len(v) > 1 else f"{v[0]:6.2f} (1 seed)"


def main():
    for split, cfg in SPLITS.items():
        rows = load_factkg(str(cfg["factkg"]))
        claims = [c for c, _ in rows]
        gold = [label_of(r) for _, r in rows]
        groups = [five_group(r["types"]) for _, r in rows]
        br = read_pickle(str(cfg["bridges"]))
        rule, use = [], []
        for c in claims:
            f = claim_features(br[c])
            rule.append(int(f["all_within_2"]) if f["n_pairs"] else 1)
            use.append(f["n_pairs"] > 0 and not NEG.search(c) and not f["all_direct"])

        def preds(folder):
            d = read_pickle(str(folder / "predictions.pkl"))
            assert list(d["claim"]) == claims, folder
            return [int(x) for x in d["prediction"]]

        seeds = [s for s in cfg["fever"] if (cfg["fever"][s] / "predictions.pkl").exists()]
        P = {}
        for s in seeds:
            P[f"FEVER s{s}"] = preds(cfg["fever"][s])
            P[f"HYBRID s{s}"] = [r if u else b for r, u, b in zip(rule, use, P[f"FEVER s{s}"])]
            P[f"P2 s{s}"] = preds(cfg["p2"][s])

        all_i = range(len(claims))
        idx = {"overall": list(all_i)} | {g: [i for i in all_i if groups[i] == g] for g in GROUPS}

        def acc(p, I):
            return 100 * sum(p[i] == gold[i] for i in I) / len(I)

        print(f"\n===== {split} (n={len(claims)}), seeds {seeds}")
        print(f"{'model':11s} " + " ".join(f"{g:>11s}" for g in idx))
        for k, p in P.items():
            print(f"{k:11s} " + " ".join(f"{acc(p, I):11.2f}" for I in idx.values()))
        print("mean +- std over seeds:")
        for fam in ("FEVER", "HYBRID", "P2"):
            print(f"  {fam:7s} " + " | ".join(f"{g} {ms([acc(P[f'{fam} s{s}'], I) for s in seeds])}"
                                              for g, I in idx.items() if g in ("overall", "multi-hop", "negation")))
        gap = [acc(P[f"P2 s{s}"], all_i) - acc(P[f"FEVER s{s}"], all_i) for s in seeds]
        print(f"  P2 - FEVER (same seed): {ms(gap)}")

        def mc(a, b):
            x = sum(P[a][i] == gold[i] != P[b][i] for i in all_i)
            y = sum(P[b][i] == gold[i] != P[a][i] for i in all_i)
            return f"{x:5d} {y:5d}  p={mcnemar_p(x, y):.3g}"

        print("McNemar (a-only-right, b-only-right, p):")
        for s in seeds:
            for a, b in [(f"P2 s{s}", f"FEVER s{s}"), (f"HYBRID s{s}", f"P2 s{s}"), (f"HYBRID s{s}", f"FEVER s{s}")]:
                print(f"  {a:11s} vs {b:11s} {mc(a, b)}")
        for i, a in enumerate(seeds):
            for b in seeds[i + 1:]:
                print(f"  FEVER s{a:<5} vs FEVER s{b:<5} {mc(f'FEVER s{a}', f'FEVER s{b}')}")


if __name__ == "__main__":
    main()
