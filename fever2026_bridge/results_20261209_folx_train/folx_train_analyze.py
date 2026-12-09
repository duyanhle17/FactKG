"""E14 (FOLX-T): the P2 model trained on Fact-FOLX-KG, analysed as fixed in PREREG.md (9/12, before the run).

  Q1  accuracy on FOLX test, overall and per category (descriptive; reference: the FOLX paper's BERT with evidence)
  Q2  primary. FOL_Quant, gold False, >= 1 entity pair, FOLX test:
      linked effect = P(pred True | all pairs linked within 2 hops) - P(pred True | not all linked)
      <= 15 points -> the habit goes away;  >= 30 -> it persists;  between -> partial.  One seed: provisional.
      Claims with an entity missing from the KG are left out, as in the reference numbers (folx_analyze.py).
  Q3  exploratory. Transfer to FactKG test (incl. gold-True accuracy) and to the K2 contrast set.

  python results_20261209_folx_train/folx_train_analyze.py      (run from fever2026_bridge/)
"""
import random
import sys
from collections import defaultdict
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from common import read_pickle  # noqa: E402
from connectivity_probe import claim_features  # noqa: E402

H = Path(__file__).resolve().parent
R = H.parent
RUN = "ft_folx_bridge5_lr2e-5_s57_e10"
NEW = H / "out" / "pred" / RUN
OLD = R / "results_20261205_folx" / "out"
FOLX_T = "P2 FOLX-trained"
OLD_FOLX = {"FEVER s57": "fever", "FEVER fix s57": "fever_fix_s57", "P2 s57": "p2_s57", "P2 s43": "p2_s43",
            "P2 s44": "p2_s44", "P2 fix s57": "p2_fix_s57"}
OLD_FACTKG = {"FEVER s57": "results_gpu01/out/p0_fever_test/predictions.pkl",
              "FEVER s43": "results_20261201_fever_seeds/p2_fever_s43_test/predictions.pkl",
              "FEVER s44": "results_20261201_fever_seeds/p2_fever_s44_test/predictions.pkl",
              "P2 s57": "results_20261117/gpu03/out/p2_bridge5_test/predictions.pkl",
              "P2 s43": "results_20261127_s43/p2_bridge5_s43_test/predictions.pkl",
              "P2 s44": "results_20261201_s44/p2_bridge5_s44_test/predictions.pkl"}
CATS = ["Quant_Free", "FOL_Quant", "Entity_Comparison", "Counting_Quant", "Counting_Comparison"]
# FOLX paper, Table 4, BERT with evidence (3 epochs, best dev checkpoint)
PAPER_BERT = {"Quant_Free": 92.25, "FOL_Quant": 66.37, "Entity_Comparison": 52.80, "Counting_Quant": 80.43,
              "Counting_Comparison": 61.42, "all": 70.12}
G3 = ("one-hop", "conjunction", "multi-hop")


def load(path):
    d = read_pickle(path)
    return d, {c: int(p) for c, p in zip(d["claim"], d["prediction"])}


def pct(xs):
    return 100 * sum(xs) / len(xs) if xs else float("nan")


def boot_ci(a, b, n=5000, seed=0):
    """95% bootstrap interval of mean(a) - mean(b) in points; a, b are 0/1 lists resampled independently."""
    rng = random.Random(seed)
    diffs = sorted(pct(rng.choices(a, k=len(a))) - pct(rng.choices(b, k=len(b))) for _ in range(n))
    return diffs[int(0.025 * n)], diffs[int(0.975 * n) - 1]


def effect(pred, linked, unlinked):
    a = [pred[c] for c in linked]
    b = [pred[c] for c in unlinked]
    lo, hi = boot_ci(a, b)
    return pct(a), pct(b), pct(a) - pct(b), lo, hi


def main():
    # ---------- FOLX ----------
    test_d, new_test = load(NEW / "folx_test" / "predictions.pkl")
    dev_d, new_dev = load(NEW / "folx_dev" / "predictions.pkl")
    br = read_pickle(OLD / "bridges_k2.pkl")
    info, tags = {}, {}
    for d, split in ((dev_d, "dev"), (test_d, "test")):
        for c, y, t in zip(d["claim"], d["label"], d["types"]):
            tags[c] = list(t)
            cat = next(x[5:] for x in t if x.startswith("folx:"))
            info[c] = {"split": split, "gold": int(y), "cat": cat, "missing": bool(br[c]["missing_in_kg"]),
                       **claim_features(br[c])}
    old = {}
    for name, key in OLD_FOLX.items():
        _, p = load(OLD / f"pred_{key}" / "predictions.pkl")
        old[name] = p
    models = {FOLX_T: {**new_dev, **new_test}, **old}

    print(f"Run {RUN}: best dev epoch 5 of 8 (early stop), dev 67.82")
    print("\n== Q1. FOLX accuracy (%), per category. FactKG-trained checkpoints get no FOLX training.")
    print(f"{'subset':22s} {'n':>5s} " + " ".join(f"{k:>15s}" for k in models) + f" {'paper BERT w/':>14s}")
    for split in ("dev", "test"):
        for cat in ["all"] + CATS:
            items = [c for c, m in info.items() if m["split"] == split and (cat == "all" or m["cat"] == cat)]
            accs = [pct([p[c] == info[c]["gold"] for c in items]) for p in models.values()]
            ref = f"{PAPER_BERT[cat]:14.2f}" if split == "test" else " " * 14
            print(f"{split + ' ' + cat:22s} {len(items):5d} " + " ".join(f"{a:15.1f}" for a in accs) + f" {ref}")
        items = [c for c, m in info.items() if m["split"] == split]
        print(f"{split + ' gold True':22s} {sum(info[c]['gold'] for c in items):5d} "
              + " ".join(f"{pct([p[c] == 1 for c in items if info[c]['gold'] == 1]):15.1f}" for p in models.values()))
        print(f"{split + ' gold False':22s} {sum(1 - info[c]['gold'] for c in items):5d} "
              + " ".join(f"{pct([p[c] == 0 for c in items if info[c]['gold'] == 0]):15.1f}" for p in models.values()))

    print("\n== Q2 (primary). Linked effect on gold-False claims = P(pred True | linked) - P(pred True | not linked)")
    print("   pre-set for the FOLX-trained model: <= 15 -> habit goes away; >= 30 -> persists; between -> partial")

    def block(title, cat, gold, split=("test",), drop_missing=True):
        sel = [c for c, m in info.items() if m["split"] in split and m["cat"] == cat and m["gold"] == gold
               and m["n_pairs"] and not (drop_missing and m["missing"])]
        lk = [c for c in sel if info[c]["all_within_2"]]
        ul = [c for c in sel if not info[c]["all_within_2"]]
        print(f"\n  {title}: linked n={len(lk)}, not linked n={len(ul)}")
        print(f"  {'model':16s} {'P(T|linked)':>12s} {'P(T|not)':>9s} {'effect':>7s}  95% bootstrap")
        out = {}
        for name, p in models.items():
            a, b, e, lo, hi = effect(p, lk, ul)
            out[name] = e
            print(f"  {name:16s} {a:12.1f} {b:9.1f} {e:7.1f}  [{lo:5.1f}; {hi:5.1f}]")
        return out

    e = block("FOL_Quant, gold False, FOLX test (PRIMARY)", "FOL_Quant", 0)
    v = e[FOLX_T]
    verdict = "the habit goes away" if v <= 15 else "the habit persists" if v >= 30 else "partial"
    print(f"  -> pre-set verdict (one seed, provisional): effect {v:.1f} -> {verdict}")
    block("same, claims with an entity missing from the KG kept (sensitivity)", "FOL_Quant", 0, drop_missing=False)
    block("same, FOLX dev + test (as in folx_analyze.py)", "FOL_Quant", 0, split=("dev", "test"))
    for cat in ("Quant_Free", "Counting_Comparison"):
        block(f"secondary, no rule: {cat}, gold False, test", cat, 0)
    block("same, FOLX dev only", "FOL_Quant", 0, split=("dev",))
    print("\n  Exploratory (not in PREREG): the same difference on gold-True claims. A model that ignores")
    print("  connectivity gives about 0 here as well; a model that uses it gives a positive number.")
    block("FOL_Quant, gold True, test", "FOL_Quant", 1)

    # Found after the results: in the primary subset, linked vs not linked is almost the claim form.
    # Linked gold-False FOL_Quant claims are universal ("all") template claims; not-linked ones are
    # existential claims made by substitution. So the primary effect also measures "all" vs "exist".
    print("\n  Exploratory: claim form inside the primary subset (FOL_Quant, gold False, test)")
    forms = defaultdict(lambda: [0, 0])
    for c, m in info.items():
        if m["split"] == "test" and m["cat"] == "FOL_Quant" and m["gold"] == 0 and m["n_pairs"]:
            form = "all" if "all" in tags[c] else "exist" if "exist" in tags[c] else "other"
            forms[(form, "linked" if m["all_within_2"] else "not linked")][0] += 1
    for (form, lk), (n, _) in sorted(forms.items()):
        print(f"    {form:6s} {lk:11s} n={n}")

    print("\n  Exploratory: linked effect inside strata of the same category, claim subtype (FOLX tags) and gold,")
    print("  dev + test, strata with >= 15 linked and >= 15 not-linked claims; pooled with weight nL*nU/(nL+nU)")
    strata = defaultdict(list)
    for c, m in info.items():
        if m["n_pairs"] and not m["missing"]:
            sub = tuple(sorted(x for x in tags[c] if not x.startswith(("folx:", "num"))))
            strata[(m["cat"], sub, m["gold"], m["all_within_2"])].append(c)
    print(f"  {'category':20s} {'subtype':44s} {'gold':>4s} {'nL':>4s} {'nU':>4s} " + " ".join(f"{k[:11]:>11s}" for k in models))
    pooled = {y: defaultdict(float) for y in (0, 1)}
    wsum = {0: 0.0, 1: 0.0}
    for (cat, sub, y, lk), cl in sorted(strata.items()):
        ul = strata.get((cat, sub, y, False), [])
        if not lk or len(cl) < 15 or len(ul) < 15:
            continue
        w = len(cl) * len(ul) / (len(cl) + len(ul))
        wsum[y] += w
        es = []
        for name, p in models.items():
            e_ = pct([p[c] for c in cl]) - pct([p[c] for c in ul])
            pooled[y][name] += w * e_
            es.append(e_)
        print(f"  {cat:20s} {'/'.join(sub):44s} {y:4d} {len(cl):4d} {len(ul):4d} " + " ".join(f"{x:11.1f}" for x in es))
    for y in (0, 1):
        print(f"  {'pooled, gold ' + ('True' if y else 'False'):70s} " + " ".join(f"{pooled[y][k] / wsum[y]:11.1f}" for k in models))

    # ---------- FactKG test ----------
    print("\n== Q3a. FactKG test (exploratory). FOLX-trained P2 vs FactKG-trained checkpoints, accuracy %")
    fk_d, fk_new = load(NEW / "factkg_test" / "predictions.pkl")
    fk = {FOLX_T: fk_new}
    for name, path in OLD_FACTKG.items():
        d, p = load(R / path)
        assert set(d["claim"]) == set(fk_d["claim"]), name
        fk[name] = p
    fbr = read_pickle(R / "from_gpu03_20261124" / "out" / "bridges_test.pkl")
    gold = dict(zip(fk_d["claim"], map(int, fk_d["label"])))
    group = dict(zip(fk_d["claim"], fk_d["group"]))
    rows = [("all", list(gold))]
    rows += [(f"gold {'True' if y else 'False'}", [c for c in gold if gold[c] == y]) for y in (1, 0)]
    for g in ("one-hop", "conjunction", "existence", "multi-hop", "negation"):
        for y in (None, 1, 0):
            sel = [c for c in gold if group[c] == g and (y is None or gold[c] == y)]
            rows.append((g + ("" if y is None else f" / {'True' if y else 'False'}"), sel))
    print(f"{'subset':26s} {'n':>5s} " + " ".join(f"{k:>15s}" for k in fk))
    for name, sel in rows:
        print(f"{name:26s} {len(sel):5d} " + " ".join(f"{pct([p[c] == gold[c] for c in sel]):15.1f}" for p in fk.values()))
    print(f"{'share predicted True':26s} {len(gold):5d} " + " ".join(f"{pct([p[c] for c in gold]):15.1f}" for p in fk.values())
          + f"   (gold True share {pct(list(gold.values())):.1f})")

    print("\n   Linked effect on FactKG test, one-hop + conjunction + multi-hop, claims with >= 1 pair")
    feat = {c: claim_features(fbr[c]) for c in gold}
    for y in (0, 1):
        sel = [c for c in gold if group[c] in G3 and gold[c] == y and feat[c]["n_pairs"]]
        lk = [c for c in sel if feat[c]["all_within_2"]]
        ul = [c for c in sel if not feat[c]["all_within_2"]]
        print(f"\n  gold {'True' if y else 'False'}: linked n={len(lk)}, not linked n={len(ul)}")
        print(f"  {'model':16s} {'P(T|linked)':>12s} {'P(T|not)':>9s} {'effect':>7s}  95% bootstrap")
        for name, p in fk.items():
            a, b, e_, lo, hi = effect(p, lk, ul)
            print(f"  {name:16s} {a:12.1f} {b:9.1f} {e_:7.1f}  [{lo:5.1f}; {hi:5.1f}]")

    # ---------- K2 ----------
    print("\n== Q3b. K2 contrast set (gold False, entities linked; labels provisional until the human check)")
    S = R / "results_20261130_k2" / "step4"
    meta = read_pickle(S / "k2_step4_meta.pkl")
    _, k2_new = load(NEW / "k2" / "predictions.pkl")
    k2 = {FOLX_T: k2_new, "FEVER s57": load(S / "pred_fever_k2" / "predictions.pkl")[1],
          "P2 s57": load(S / "pred_p2s57_k2" / "predictions.pkl")[1]}
    con = [m for m in meta if m["role"] == "contrast"]
    org = [m for m in meta if m["role"] == "original"]
    sets = {"contrast, all (acc = share False)": (con, 0),
            "contrast, direct link": ([m for m in con if m["kind"] == "direct"], 0),
            "contrast, 2-hop link": ([m for m in con if m["kind"] == "2hop"], 0),
            "originals (gold True)": (org, 1)}
    print(f"  {'subset':36s} {'n':>4s} " + " ".join(f"{k:>15s}" for k in k2))
    for name, (items, y) in sets.items():
        print(f"  {name:36s} {len(items):4d} " + " ".join(f"{pct([p[m['claim']] == y for m in items]):15.1f}"
                                                         for p in k2.values()))
    print(f"  {'pair right (original True AND contrast False)':36s} {len(con):4d} "
          + " ".join(f"{pct([p[m['orig_claim']] == 1 and p[m['claim']] == 0 for m in con]):15.1f}" for p in k2.values()))
    print(f"  {'P(T|original) - P(T|contrast)':36s} {len(con):4d} "
          + " ".join(f"{pct([p[m['orig_claim']] for m in con]) - pct([p[m['claim']] for m in con]):15.1f}"
                     for p in k2.values()))
    by_rel = defaultdict(list)
    for m in con:
        by_rel[m["relation"].lstrip("~")].append(m)
    print("  by relation of the original fact (n >= 8), accuracy on contrast claims:")
    for rel, items in sorted(by_rel.items(), key=lambda kv: -len(kv[1])):
        if len(items) >= 8:
            print(f"    {rel:16s} n={len(items):3d} " + " ".join(f"{k} {pct([p[m['claim']] == 0 for m in items]):5.1f}"
                                                            for k, p in k2.items()))


if __name__ == "__main__":
    main()
