"""P2 bridge5, original code (FP32, batch 4, LR 5e-6, 10 epochs): seeds 57, 43, 44 on test and dev.

Prints per-seed accuracy by FactKG group, mean +- sample std over the three seeds, pairwise McNemar
between seeds, and HYBRID (FEVER + 1-bit connectivity rule, frozen 23/11) against every seed.

  python results_20261201_s44/seeds_analyze.py      (run from fever2026_bridge/)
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
SPLITS = {
    "test": dict(factkg=DATA / "factkg_test.pickle",
                 bridges=R / "from_gpu03_20261124/out/bridges_test.pkl",
                 fever=R / "results_gpu01/out/p0_fever_test/predictions.pkl",
                 seeds={57: R / "results_20261117/gpu03/out/p2_bridge5_test/predictions.pkl",
                        43: R / "results_20261127_s43/p2_bridge5_s43_test/predictions.pkl",
                        44: R / "results_20261201_s44/p2_bridge5_s44_test/predictions.pkl"}),
    "dev": dict(factkg=DATA / "factkg_dev.pickle",
                bridges=R / "from_gpu03_20261124/out/bridges_dev.pkl",
                fever=R / "from_gpu03_20261124/out/p0_fever_dev/predictions.pkl",
                seeds={57: R / "from_gpu03_20261124/out/p2_bridge5_dev/predictions.pkl",
                       43: R / "results_20261127_s43/p2_bridge5_s43_dev/predictions.pkl",
                       44: R / "results_20261201_s44/p2_bridge5_s44_dev/predictions.pkl"}),
}
GROUPS = ["one-hop", "multi-hop", "conjunction", "existence", "negation"]


def main():
    for split, cfg in SPLITS.items():
        rows = load_factkg(str(cfg["factkg"]))
        claims = [c for c, _ in rows]
        gold = [label_of(r) for _, r in rows]
        groups = [five_group(r["types"]) for _, r in rows]

        def preds(path):
            d = read_pickle(str(path))
            assert list(d["claim"]) == claims, path
            return [int(x) for x in d["prediction"]]

        P = {f"P2 s{s}": preds(p) for s, p in cfg["seeds"].items()}
        fever = preds(cfg["fever"])
        br = read_pickle(str(cfg["bridges"]))
        hyb = []
        for c, b in zip(claims, fever):
            f = claim_features(br[c])
            rule = int(f["all_within_2"]) if f["n_pairs"] else 1
            use = f["n_pairs"] > 0 and not NEG.search(c) and not f["all_direct"]
            hyb.append(rule if use else b)
        P["FEVER"] = fever
        P["HYBRID"] = hyb

        idx_all = range(len(claims))
        idx_g = {g: [i for i in idx_all if groups[i] == g] for g in GROUPS}

        def acc(p, idx):
            return 100 * sum(p[i] == gold[i] for i in idx) / len(idx)

        print(f"\n===== {split} (n={len(claims)})")
        print(f"{'model':10s} {'overall':>8s} " + " ".join(f"{g:>11s}" for g in GROUPS))
        for k, p in P.items():
            print(f"{k:10s} {acc(p, idx_all):8.2f} " + " ".join(f"{acc(p, idx_g[g]):11.2f}" for g in GROUPS))
        seeds = [k for k in P if k.startswith("P2")]
        for name, idx in [("overall", idx_all)] + list(idx_g.items()):
            v = [acc(P[k], idx) for k in seeds]
            print(f"  P2 mean+-std {name:12s} {statistics.mean(v):6.2f} +- {statistics.stdev(v):.2f}  "
                  f"(min {min(v):.2f}, max {max(v):.2f})")

        def mc(a, b):
            x = sum(P[a][i] == gold[i] != P[b][i] for i in idx_all)
            y = sum(P[b][i] == gold[i] != P[a][i] for i in idx_all)
            return x, y, mcnemar_p(x, y)

        print("  McNemar (a-only-right, b-only-right, p):")
        pairs = [(a, b) for i, a in enumerate(seeds) for b in seeds[i + 1:]]
        pairs += [("HYBRID", s) for s in seeds] + [(s, "FEVER") for s in seeds]
        for a, b in pairs:
            x, y, p = mc(a, b)
            print(f"    {a:7s} vs {b:7s} {x:5d} {y:5d}  p={p:.3g}")


if __name__ == "__main__":
    main()
