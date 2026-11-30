"""K2 (named-subject source): False-but-linked contrast claims from one-hop and conjunction claims.

Why a second source: multi-hop FactKG claims hide the middle entity ("He was born in Moscow and
played for X"), so after a substitution the claim says "someone ..." and the KG cannot prove it
false (k2_build_contrast.py v1-v5, 30/11). One-hop and conjunction claims name the subject:
"Alan Bean was born in Wheeler, Texas." Changing the object gives "Alan Bean was born in Houston",
which the KG can refute because a person has one birth place, while Alan Bean and Houston stay
linked (he died there), so "linked => True" is fooled.

For a True dev claim with a 1-relation gold edge a -r-> t (FactKG `Evidence`), replace t (as
written in the claim) by t' where
  1. same slot      : t' is the object of r for something else (t' has relation inverse(r)) and
                      relation-key Jaccard(t, t') >= --min-type-sim;
  2. linked         : t' is a direct neighbour of a through another relation r' (preferred:
                      "born in the city where he died"), else 2 hops away; with more entities,
                      t' must be within 2 hops of every other claim entity;
  3. false (KG)     : t' is not among a's r-values;
  4. closed         : the KG answer is trusted only for (nearly) single-valued facts: either a has
                      exactly one r-value and r is single-valued for >= --min-func of its subjects,
                      or t' has exactly one inverse(r)-value (not a) and inverse(r) is single-valued;
  5. not a synonym  : r' is not a near-synonym of r (location vs city ...);
  6. not a relative : t' is not a neighbour of t, does not contain / sit inside t through
                      location-like edges, and the names do not contain each other;
  7. whole-word substitution only.
Dev only; the test split is not touched. Labels are KG labels: human check required (H3).

  python k2_build_contrast_named.py --kg KG/dbpedia_2015_undirected_light.pickle \
      --factkg DATA/factkg_dev.pickle --out-dir OUT/k2_named
"""
from __future__ import annotations

import argparse
import csv
import random
import time
from collections import Counter
from itertools import permutations
from pathlib import Path

from common import five_group, inverse_relation, load_factkg, read_pickle, write_pickle
from k2_build_contrast import (REL_GROUPS, find_word, inside_or_around, linked2, neighbour_set,
                               rel_tokens, surface, type_sim, usable_name)

# Finer than k2_build_contrast.REL_GROUPS: here "born in the city where he died" is the hardest,
# most useful contrast, so birthPlace / deathPlace / residence / nationality are kept apart, and
# capital / largestCity are not location synonyms ("the capital of X is <its largest city>").
NARROW_GROUPS = [
    {"birthplace", "placeofbirth", "hometown"},
    {"deathplace", "placeofdeath", "restingplace"},
    {"location", "city", "country", "region", "state", "ispartof", "subdivisionname", "locationcity",
     "locationcountry", "county", "district", "province", "municipality", "ground", "address",
     "headquarter", "headquarters", "site", "tenant", "areaserved"},
    {"nationality", "citizenship"},
] + REL_GROUPS[1:]
GENERIC = {"name", "place", "date", "year", "number", "type", "title", "main", "current", "official"}


def near_synonym(r, rp):
    a, b = r.lstrip("~").lower(), rp.lstrip("~").lower()
    if a == b or any(a in g and b in g for g in NARROW_GROUPS):
        return True
    stems = lambda rel: {t[:4] for t in rel_tokens(rel) if t not in GENERIC and len(t) >= 3}
    return bool(stems(r) & stems(rp))


def functionality(kg, wanted):
    """relation -> share of its subjects with exactly one value (one pass over the KG)."""
    subj, single = Counter(), Counter()
    for rels in kg.values():
        for rel, tails in rels.items():
            if rel in wanted:
                subj[rel] += 1
                single[rel] += len(tails) == 1
    return {r: single[r] / subj[r] for r in subj}


def substitutes(kg, claim, rec, a, r, t, others, func, args, stats):
    inv_r = inverse_relation(r)
    a_vals = set(kg.get(a, {}).get(r, ()))
    a_closed = len(a_vals) == 1 and func.get(r, 0) >= args.min_func
    t_nb = neighbour_set(kg, t, 10 ** 7) or set()
    st = surface(t).lower()
    cache = {}

    def check(tp, kind, path):
        if tp == t or tp in rec["Entity_set"] or tp in a_vals or not usable_name(tp) or tp not in kg:
            return None
        nb = kg[tp]
        if inv_r not in nb:
            stats["reject/other_slot"] += 1
            return None
        tp_vals = set(nb[inv_r])
        tp_closed = len(tp_vals) == 1 and a not in tp_vals and func.get(inv_r, 0) >= args.min_func
        if not (a_closed or tp_closed):
            stats["reject/not_closed"] += 1
            return None
        sim = type_sim(kg, t, tp)
        if sim < args.min_type_sim:
            stats["reject/other_type"] += 1
            return None
        sp = surface(tp).lower()
        if tp in t_nb or st in sp or sp in st or inside_or_around(kg, tp, t) or inside_or_around(kg, t, tp):
            stats["reject/relative_of_target"] += 1
            return None
        if not all(linked2(kg, tp, o, cache, args.link_cap) for o in others):
            stats["reject/not_linked_to_other_entity"] += 1
            return None
        return {"tp": tp, "kind": kind, "path": path, "sim": round(sim, 3)}

    found, seen = [], set()
    for rp, tails in kg.get(a, {}).items():          # direct neighbours first
        if rp == r or len(tails) > args.hub_cap:
            continue
        if near_synonym(r, rp):
            stats["reject/near_synonym_relation"] += 1
            continue
        for tp in tails:
            if tp in seen:
                continue
            seen.add(tp)
            c = check(tp, "direct", [a, rp, tp])
            if c:
                found.append(c)
    if len(found) < args.per_fact:                    # then 2 hops: a -r1'-> x' -r2'-> t'
        visits = 0
        for r1p, xs in kg.get(a, {}).items():
            if r1p == r or len(xs) > args.hub_cap or near_synonym(r, r1p):
                continue
            for xp in xs:
                nbx = kg.get(xp, {})
                if sum(len(v) for v in nbx.values()) > args.hub_mid:
                    continue
                for r2p, tps in nbx.items():
                    if near_synonym(r, r2p):
                        continue
                    for tp in tps:
                        visits += 1
                        if tp in seen or visits > args.visit_cap:
                            continue
                        seen.add(tp)
                        c = check(tp, "2hop", [a, r1p, xp, r2p, tp])
                        if c:
                            found.append(c)
    order = {"direct": 0, "2hop": 1}
    found.sort(key=lambda c: (order[c["kind"]], -c["sim"], c["tp"]))
    return found[:args.per_fact]


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--kg", required=True)
    ap.add_argument("--factkg", required=True, help="dev pickle")
    ap.add_argument("--out-dir", required=True)
    ap.add_argument("--groups", default="one-hop,conjunction")
    ap.add_argument("--hub-cap", type=int, default=5000)
    ap.add_argument("--hub-mid", type=int, default=2000)
    ap.add_argument("--visit-cap", type=int, default=20_000, help="2-hop candidates looked at per fact")
    ap.add_argument("--min-type-sim", type=float, default=0.2)
    ap.add_argument("--min-func", type=float, default=0.9, help="rule 4")
    ap.add_argument("--link-cap", type=int, default=3_000_000)
    ap.add_argument("--per-fact", type=int, default=2)
    ap.add_argument("--sample", type=int, default=400, help="size of the review / annotation sample")
    ap.add_argument("--seed", type=int, default=2026)
    args = ap.parse_args()
    out_dir = Path(args.out_dir)
    out_dir.mkdir(parents=True, exist_ok=True)
    rng = random.Random(args.seed)
    groups = set(args.groups.split(","))

    rows = load_factkg(args.factkg)
    pool = [(i, c, r) for i, (c, r) in enumerate(rows)
            if five_group(r["types"]) in groups and bool(r["Label"][0])]
    wanted = set()
    for _, _, rec in pool:
        for chains in rec["Evidence"].values():
            for ch in chains:
                if len(ch) == 1:
                    wanted |= {ch[0], inverse_relation(ch[0])}
    print(f"True dev claims in {sorted(groups)}: {len(pool)}; relations: {len(wanted)}", flush=True)
    t0 = time.time()
    kg = read_pickle(args.kg)
    print(f"KG loaded: {len(kg)} entities in {time.time() - t0:.0f}s", flush=True)
    t0 = time.time()
    func = functionality(kg, wanted)
    print(f"functionality computed in {time.time() - t0:.0f}s", flush=True)

    stats, made, done, fact_cache = Counter(), [], set(), {}
    for idx, claim, rec in pool:
        got = []
        for a, t in permutations(rec["Entity_set"], 2):
            chains = [c for c in rec["Evidence"].get(a, []) if len(c) == 1]
            if not usable_name(t) or t not in kg or a not in kg:
                continue
            for (r,) in chains:
                if t not in kg[a].get(r, ()):
                    continue                          # this chain does not lead to t
                fact = (a, r, t)
                m = find_word(claim, surface(t))
                if not m:
                    stats["skip/target_not_written"] += 1
                    continue
                others = [e for e in rec["Entity_set"] if e not in (a, t)]
                ckey = fact + tuple(sorted(others))
                if ckey not in fact_cache:
                    fact_cache[ckey] = substitutes(kg, claim, rec, a, r, t, others, func, args, stats)
                for c in fact_cache[ckey]:
                    key = fact + (c["tp"],)
                    got.append({
                        "id": idx, "group": five_group(rec["types"]), "orig_claim": claim,
                        "new_claim": claim[:m.start()] + surface(c["tp"]) + claim[m.end():],
                        "a": a, "relation": r, "replaced": t, "substitute": c["tp"], "kind": c["kind"],
                        "link_path": c["path"], "type_sim": c["sim"], "func": round(func.get(r, 0), 3),
                        "dup": key in done,
                        "new_record": {"Label": [False], "Entity_set": others + [a, c["tp"]],
                                       "Evidence": {a: [[r]], c["tp"]: [[inverse_relation(r)]]},
                                       "types": list(rec["types"]) + ["k2_contrast"]},
                    })
                    done.add(key)
                if got:
                    break
            if got:
                break
        stats["claims_used" if got else "claims_skipped"] += 1
        made.extend(got)
    del kg

    uniq = [r for r in made if not r["dup"]]
    stats["contrast_claims_all"] = len(made)
    stats["unique_fact_substitute_pairs"] = len(uniq)
    stats["unique_facts"] = len({(r["a"], r["relation"], r["replaced"]) for r in uniq})
    stats["direct"] = sum(r["kind"] == "direct" for r in uniq)
    for g in sorted(groups):
        stats[f"group/{g}"] = sum(r["group"] == g for r in uniq)
    sample = rng.sample(uniq, min(args.sample, len(uniq)))
    sample.sort(key=lambda r: r["id"])

    write_pickle({r["new_claim"]: r["new_record"] for r in made}, out_dir / "k2n_contrast_dev_all.pkl")
    write_pickle(uniq, out_dir / "k2n_unique_details.pkl")
    with open(out_dir / f"k2n_sample{len(sample)}.tsv", "w", newline="", encoding="utf-8") as f:
        w = csv.writer(f, delimiter="\t")
        w.writerow(["id", "group", "orig_claim", "new_claim", "relation", "replaced", "substitute",
                    "kind", "link_path", "human_label(True/False/Unclear)", "note"])
        for r in sample:
            w.writerow([r["id"], r["group"], r["orig_claim"], r["new_claim"], r["relation"], r["replaced"],
                        r["substitute"], r["kind"], " | ".join(map(str, r["link_path"])), "", ""])
    for k, v in sorted(stats.items()):
        print(f"  {k}: {v}")


if __name__ == "__main__":
    main()
