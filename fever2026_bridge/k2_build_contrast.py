"""K2 pilot (v5): contrast claims that are FALSE but whose entities stay linked within 2 hops.

FactKG makes False claims by substituting an entity "outside 4 hops", so "linked => True"
almost always works (report 25/11). Here the substitute is chosen to stay linked, so a model
must read the relations to reject the claim. Dev only; the test split is not touched.

Input: multi-hop True dev claims (2 or 3 entities) whose FactKG `Evidence` has a 2-relation
chain a -r1-> x -r2-> t. Replace t (as written in the claim) by t' where
  1. same slot   : a -r1'-> x' -r2-> t' with the SAME last relation r2, so the claim stays well typed;
  2. linked      : that path links a and t'; with 3 entities, t' must also be within 2 hops of
                   the third entity, so the connectivity rule still says True;
  3. false (KG)  : t' is not an end of the claim's own chain (r1, r2) from a;
  4. other kind  : x' has no relation inverse(r1), is not a gold middle node and not next to one;
v2 filters, added after reading the v1 output (many v1 claims were true after all):
  5. no near-synonym first relation: r1' not in the same group as r1 (location-like, media
     company, field/knownFor, related/predecessor, team/club, ...) and no shared word stem
     (editor/editing);
  6. no hub in the middle: degree(x') <= --hub-mid (United States, Washington D.C., years, "15");
  7. same type   : relation-key Jaccard(t, t') >= --min-type-sim (KG has no rdf:type);
  8. not a relative of t: t' not linked to t by a direct edge, names do not contain each other;
  9. whole-word substitution only (no "Tomatoes" -> "Espressoes").
v3, after reading 30 v2 claims (16 usable, 9 true after all, 5 unclear):
 10. few witnesses: the claim says "some x with a -r1-> x and x -r2-> t'". The KG is a
     closed world only where such sets are small, so min(|a -r1-> .|, |. -r2-> t'|) must be
     <= --max-witnesses ("someone born in Moscow played for Ukraine" is out: hundreds of
     people on both sides, and the KG misses many of them);
 11. more near-synonym groups (runtime/length/duration, network/creator, nationality/foundation,
     governmentType) and no "Portal:"/"Category:" names;
 12. up to --per-fact substitutes per underlying fact (FactKG dev repeats each fact in several
     paraphrases, so one substitute per fact gives too few contrast claims).
v4, after reading 30 v3 claims (19 usable):
 13. more near-synonym groups (built/yearOfConstruction/opened, firstAired/releaseDate,
     product/industry, ingredient/variations, party/profession, tenant as a location relation);
 14. t' must not lie inside or around a: no location-like edge between t' and a, directly or
     through one more location-like edge ("born in Herzliya, died in Israel" is true).
v5, after reading 45 v4 claims (most "someone born in <big place> played for <club>" claims
may well be true outside the KG):
 15. closed side (replaces rule 10): the claim is "some x with a -r1-> x and x -r2-> t'", and the
     KG answer "no such x" is trusted only if one side is a closed, small set:
       - a is a literal (a number or date) and at most 30 x of the right kind have it, or
       - at most --closed-max x of the right kind are linked to a (a film's producers), or
       - at most --closed-max x are linked to t' (a politician's successors);
 16. manager/team/chairman and occupation/knownFor are near-synonyms too.
Among valid t', the one most similar in type to t is taken (harder, more fluent).
Labels are closed-world KG labels: a human check of a sample is required (H3, report 25/11).

  python k2_build_contrast.py --kg KG/dbpedia_2015_undirected_light.pickle \
      --factkg DATA/factkg_dev.pickle --out-dir OUT/k2_v2
"""
from __future__ import annotations

import argparse
import csv
import random
import re
import time
from collections import Counter
from itertools import permutations
from pathlib import Path

from common import five_group, inverse_relation, load_factkg, read_pickle, write_pickle

REL_GROUPS = [
    {"location", "country", "city", "region", "state", "ispartof", "subdivisionname", "capital",
     "largestcity", "locationcity", "locationcountry", "county", "district", "province", "municipality",
     "residence", "hometown", "headquarter", "headquarters", "ground", "foundationplace", "address",
     "birthplace", "deathplace", "nationality", "citizenship", "origin", "stateoforigin", "areaserved",
     "foundation", "governmenttype", "tenant"},
    {"network", "distributor", "broadcastnetwork", "channel", "publisher", "company", "studio",
     "productioncompany", "producer", "owner", "parentcompany", "label", "recordlabel", "operator",
     "sistername", "sisterstation", "creator"},
    {"runtime", "length", "duration"},
    {"firstaired", "releasedate", "released", "premiere", "airdate", "broadcastdate", "lastaired"},
    {"built", "yearofconstruction", "completiondate", "opened", "openingdate", "established", "founded",
     "foundingyear", "foundingdate", "buildingstartdate", "formationyear", "formationdate"},
    {"product", "products", "industry", "service", "services"},
    {"ingredient", "mainingredient", "variations", "ingredientname"},
    {"party", "profession", "ideology"},
    {"field", "knownfor", "academicdiscipline", "maininterests", "notableidea", "discipline", "occupation"},
    {"related", "relatedmeanoftransportation", "predecessor", "successor", "relative", "relation"},
    {"creator", "author", "writer", "developer", "designer", "founder", "foundedby", "keyperson"},
    {"team", "club", "clubs", "currentclub", "youthclubs", "nationalteam", "managerclub", "managerclubs",
     "league", "manager", "coach", "chairman"},
    {"leader", "leadername", "leadertitle", "president", "primeminister", "governor", "mayor"},
    {"language", "languages", "officiallanguage", "spokenin"},
]
GENERIC = {"name", "place", "date", "year", "number", "type", "title", "main", "current", "official"}


def rel_tokens(rel):
    return [t.lower() for t in re.findall(r"[A-Z]?[a-z]+|[A-Z]+(?![a-z])|\d+", rel.lstrip("~"))]


def near_synonym(r, rp):
    a, b = r.lstrip("~").lower(), rp.lstrip("~").lower()
    if any(a in g and b in g for g in REL_GROUPS):
        return True
    stems = lambda rel: {t[:4] for t in rel_tokens(rel) if t not in GENERIC and len(t) >= 3}
    return bool(stems(r) & stems(rp))


def is_literal(e):
    return e.startswith('"')


def surface(e):
    """DBpedia id -> text as it would appear in a claim: drop "_(disambiguation)", "_" -> " "."""
    return re.sub(r"_\([^)]*\)$", "", e).replace("_", " ").strip()


def usable_name(e):
    s = surface(e)
    return (not is_literal(e) and "%" not in e and "__" not in e and ":" not in e and len(s) >= 3
            and not re.fullmatch(r"[\d .,\-]+", s))


def find_word(claim, text):
    return re.search(r"(?<!\w)" + re.escape(text) + r"(?!\w)", claim, flags=re.I)


def degree(kg, e):
    return sum(len(v) for v in kg.get(e, {}).values())


def neighbour_set(kg, e, cap):
    out = set()
    for tails in kg.get(e, {}).values():
        out.update(tails)
        if len(out) > cap:
            return None
    return out


def chain_ends(kg, a, chain):
    cur = {a}
    for rel in chain:
        nxt = set()
        for x in cur:
            nxt.update(kg.get(x, {}).get(rel, ()))
        cur = nxt
    return cur


LOC = REL_GROUPS[0]


def inside_or_around(kg, tp, a, cap=2000):
    """True if tp and a are joined by a location-like edge, directly or via one more such edge."""
    def loc_nb(e):
        out = set()
        for rel, tails in kg.get(e, {}).items():
            if rel.lstrip("~").lower() in LOC and len(tails) <= cap:
                out.update(tails)
        return out
    first = loc_nb(tp)
    if a in first:
        return True
    return any(a in loc_nb(y) for y in list(first)[:50])


def type_sim(kg, u, v):
    ku, kv = set(kg.get(u, {})), set(kg.get(v, {}))
    return len(ku & kv) / len(ku | kv) if ku and kv else 0.0


def linked2(kg, u, v, cache, cap):
    """True if u and v are linked directly or through one middle node."""
    nu = cache.get(u) if u in cache else cache.setdefault(u, neighbour_set(kg, u, cap))
    if nu is None:
        return False
    if v in nu:
        return True
    nv = cache.get(v) if v in cache else cache.setdefault(v, neighbour_set(kg, v, cap))
    return nv is not None and not nu.isdisjoint(nv)


def build_one(kg, claim, rec, a, t, chain, others, args, rng, stats):
    """All valid contrast claims for one (a, t, chain), best type match first (at most --per-fact)."""
    r1, r2 = chain
    inv_r2 = inverse_relation(r2)
    a_side = sum(1 for x in kg.get(a, {}).get(r1, ()) if r2 in kg.get(x, {}))  # x of the right kind
    m = find_word(claim, surface(t))
    if not m:
        stats["reject_claim/target_not_written"] += 1
        return []
    ends = chain_ends(kg, a, chain)
    if t not in ends:
        stats["reject_claim/gold_chain_not_in_kg"] += 1
        return []
    gold_mids = [x for x in kg.get(a, {}).get(r1, ()) if t in kg.get(x, {}).get(r2, ())]
    near_gold = set(gold_mids)
    for x in gold_mids[:5]:
        near_gold |= neighbour_set(kg, x, args.hub_mid * 10) or set()
    t_nb = neighbour_set(kg, t, 10 ** 7) or set()
    inv_r1, st = inverse_relation(r1), surface(t).lower()

    cands = {}
    for r1p, xs in kg.get(a, {}).items():
        if r1p == r1 or len(xs) > args.hub_cap:
            continue
        if near_synonym(r1, r1p):
            stats["reject_cand/near_synonym_relation"] += len(xs)
            continue
        for xp in xs:
            nb = kg.get(xp, {})
            if r2 not in nb:
                continue
            if inv_r1 in nb or xp in near_gold:
                stats["reject_cand/same_kind_or_near_gold_middle"] += 1
                continue
            if degree(kg, xp) > args.hub_mid:
                stats["reject_cand/hub_middle"] += 1
                continue
            for tp in nb[r2]:
                if tp in cands or tp in ends or tp in rec["Entity_set"] or not usable_name(tp):
                    continue
                sp = surface(tp).lower()
                if tp in t_nb or st in sp or sp in st:
                    stats["reject_cand/relative_of_target"] += 1
                    continue
                if any(inside_or_around(kg, tp, e) for e in [a] + others):
                    stats["reject_cand/inside_or_around_anchor"] += 1
                    continue
                closed = ((is_literal(a) and a_side <= args.max_witnesses) or a_side <= args.closed_max
                          or len(kg.get(tp, {}).get(inv_r2, ())) <= args.closed_max)
                if not closed:
                    stats["reject_cand/open_world_risk"] += 1
                    continue
                sim = type_sim(kg, t, tp)
                if sim < args.min_type_sim:
                    stats["reject_cand/other_type"] += 1
                    continue
                cands[tp] = (sim, r1p, xp)
    if not cands:
        stats["reject_claim/no_candidate"] += 1
        return []
    cache, out = {}, []
    order = sorted(cands, key=lambda c: (-cands[c][0], rng.random()))
    for tp in order:
        if len(out) >= args.per_fact:
            break
        if all(linked2(kg, tp, o, cache, args.link_cap) for o in others):
            sim, r1p, xp = cands[tp]
            out.append({
                "orig_claim": claim, "new_claim": claim[:m.start()] + surface(tp) + claim[m.end():],
                "a": a, "replaced": t, "substitute": tp, "type_sim": round(sim, 3),
                "gold_path": [a, r1, gold_mids[0], r2, t], "link_path": [a, r1p, xp, r2, tp],
                "n_substitutes": len(cands), "n_entities": len(rec["Entity_set"]), "types": rec["types"],
                "new_record": {"Label": [False], "Entity_set": list(others) + [a, tp],
                               "Evidence": {a: [list(chain)], tp: [[inverse_relation(r2), inverse_relation(r1)]]},
                               "types": list(rec["types"]) + ["k2_contrast"]},
            })
    if not out:
        stats["reject_claim/not_linked_to_third_entity"] += 1
    return out


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--kg", required=True)
    ap.add_argument("--factkg", required=True, help="dev pickle")
    ap.add_argument("--out-dir", required=True)
    ap.add_argument("--hub-cap", type=int, default=5000, help="skip relations of a with more tails")
    ap.add_argument("--hub-mid", type=int, default=2000, help="max degree of the middle node x'")
    ap.add_argument("--min-type-sim", type=float, default=0.2)
    ap.add_argument("--link-cap", type=int, default=3_000_000, help="max neighbour-set size in the 3rd-entity check")
    ap.add_argument("--max-entities", type=int, default=3)
    ap.add_argument("--max-witnesses", type=int, default=30, help="rule 15, literal anchors")
    ap.add_argument("--closed-max", type=int, default=3, help="rule 15, entity anchors / substitutes")
    ap.add_argument("--per-fact", type=int, default=3, help="substitutes per underlying fact")
    ap.add_argument("--pilot", type=int, default=300, help="size of the sample for human checking")
    ap.add_argument("--seed", type=int, default=2026)
    args = ap.parse_args()
    out_dir = Path(args.out_dir)
    out_dir.mkdir(parents=True, exist_ok=True)
    rng = random.Random(args.seed)

    rows = load_factkg(args.factkg)
    pool = [(i, c, r) for i, (c, r) in enumerate(rows) if five_group(r["types"]) == "multi-hop"
            and bool(r["Label"][0]) and 2 <= len(r["Entity_set"]) <= args.max_entities]
    print(f"multi-hop True dev claims with 2..{args.max_entities} entities: {len(pool)}", flush=True)
    t0 = time.time()
    kg = read_pickle(args.kg)
    print(f"KG loaded: {len(kg)} entities in {time.time() - t0:.0f}s", flush=True)

    stats, made = Counter(), []
    for idx, claim, rec in pool:
        results = []
        for a, t in permutations(rec["Entity_set"], 2):
            chains = [c for c in rec["Evidence"].get(a, []) if len(c) == 2]
            if not chains or not usable_name(t) or t not in kg or a not in kg:
                continue
            others = [e for e in rec["Entity_set"] if e not in (a, t)]
            results = build_one(kg, claim, rec, a, t, chains[0], others, args, rng, stats)
            if results:
                break
        stats["claims_used" if results else "claims_skipped"] += 1
        for r in results:
            r["id"] = idx
            made.append(r)
    del kg

    # human-check sample: one claim per (underlying fact, substitute); FactKG repeats paraphrases
    seen, uniq, per_fact = set(), [], Counter()
    for r in made:
        fact = (r["a"], r["replaced"], tuple(r["gold_path"][1::2]))
        key = fact + (r["substitute"],)
        if key not in seen and per_fact[fact] < args.per_fact:
            seen.add(key)
            per_fact[fact] += 1
            uniq.append(r)
    stats["unique_facts"] = len(per_fact)
    pilot = rng.sample(uniq, min(args.pilot, len(uniq)))
    pilot.sort(key=lambda r: r["id"])

    write_pickle({r["new_claim"]: r["new_record"] for r in made}, out_dir / "k2_contrast_dev_all.pkl")
    write_pickle(made, out_dir / "k2_contrast_dev_all_details.pkl")
    cols = ["id", "orig_claim", "new_claim", "replaced", "substitute", "gold_path", "link_path",
            "type_sim", "human_label(True/False/Unclear)", "note"]
    with open(out_dir / f"k2_pilot{len(pilot)}_for_annotation.tsv", "w", newline="", encoding="utf-8") as f:
        w = csv.writer(f, delimiter="\t")
        w.writerow(cols)
        for r in pilot:
            w.writerow([r["id"], r["orig_claim"], r["new_claim"], r["replaced"], r["substitute"],
                        " | ".join(map(str, r["gold_path"])), " | ".join(map(str, r["link_path"])),
                        r["type_sim"], "", ""])
    stats["unique_fact_substitute_pairs"] = len(uniq)
    stats["pilot"] = len(pilot)
    stats["made_3_entities"] = sum(r["n_entities"] == 3 for r in made)
    for k, v in sorted(stats.items()):
        print(f"  {k}: {v}")


if __name__ == "__main__":
    main()
