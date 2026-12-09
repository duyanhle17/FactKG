"""A4 (pre-registered 9/12 in DINH_HUONG_VA_KHUNG_PAPER.md, RQ3): the connectivity rule on FOLX train.

Rule: True iff all entity pairs are linked within 2 hops. Subset fixed before looking: Quant_Free claims joined
by "and" (no "or", no "negative" tag), >= 1 entity pair, no entity missing from the KG.
  rule accuracy >= 85% -> the substitution leak recurs on unseen data; <= 65% -> 89.7% on dev + test was luck.
Dev and test are printed as a check against E11 (89.7% on dev + test).

Run on GPU-03 from ~/duyanh_bridge/code (bridges from folx_inputs.sh):
  python a4_train_rule.py ../out/folx_train/bridges_k2.pkl ../data/folx/splits
"""
import pickle
import sys


def claim_features(entry):  # same as connectivity_probe.claim_features
    pairs = entry["pairs"]
    linked = [bool(p["direct"]) or p["n2"] > 0 for p in pairs]
    return {"n_pairs": len(pairs), "all_within_2": all(linked)}


def form(t):
    return "or" if "or" in t else "negative" if "negative" in t else "and"


def main():
    br = pickle.load(open(sys.argv[1], "rb"))
    for split in ("train", "dev", "test"):
        cl = pickle.load(open(f"{sys.argv[2]}/factkg_{split}.pickle", "rb"))
        for fm in ("and", "or", "negative", "ALL"):
            rows = []
            for c, r in cl.items():
                t, b = r["types"], br[c]
                if b["missing_in_kg"]:
                    continue
                if fm != "ALL" and ("folx:Quant_Free" not in t or form(t) != fm):
                    continue
                f = claim_features(b)
                if f["n_pairs"]:
                    rows.append((int(r["Label"][0]), int(f["all_within_2"])))
            acc = 100 * sum(y == lk for y, lk in rows) / len(rows)
            lt = [lk for y, lk in rows if y == 1]
            lf = [lk for y, lk in rows if y == 0]
            name = "all categories" if fm == "ALL" else "Quant_Free " + fm
            print(f"{split:5s} {name:22s} n={len(rows):5d} (True {len(lt):5d}) linked<=2: True "
                  f"{100 * sum(lt) / max(len(lt), 1):5.1f}% False {100 * sum(lf) / max(len(lf), 1):5.1f}% | rule acc {acc:5.1f}")
            if split == "train" and fm == "and":
                verdict = "leak recurs" if acc >= 85 else "89.7% was luck" if acc <= 65 else "partial"
                print(f"      -> pre-set verdict (A4): {verdict}")


if __name__ == "__main__":
    main()
