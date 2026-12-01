"""BD (BirthPlace/DeathPlace, Syed et al., CIKM 2018) -> FactKG-format claims.

Source: the BPDP_Dataset folder of github.com/ltphen/favel (branch develop), linked from the HybridFC README.
Each .ttl file holds one assertion `person dbo:birthPlace|dbo:deathPlace place` with a True/False label taken
from its folder. False assertions swap birth and death place, so person and place stay related in DBpedia.

Claims are written with one fixed template per relation, in the style of FactKG one-hop claims:
  birthPlace -> "<person> was born in <place>."      deathPlace -> "<person> died in <place>."
Entity names are DBpedia resource names (URL-decoded), as in FactKG's Entity_set. No claim is filtered here;
entities missing from the FactKG KG are reported by the server-side step.

  python bd_make_claims.py --bpdp-dir .../BPDP_Dataset --out bd_claims.pkl --meta bd_meta.tsv
"""
from __future__ import annotations

import argparse
import re
from collections import Counter
from pathlib import Path
from urllib.parse import unquote

from common import write_pickle

RES = "http://dbpedia.org/resource/"
TEMPLATE = {"birthPlace": "{p} was born in {o}.", "deathPlace": "{p} died in {o}."}


def parse(path: Path):
    text = path.read_text(encoding="utf-8")
    m = re.search(r"<" + re.escape(RES) + r"([^>]+)>\s+dbo:(birthPlace|deathPlace)\s+<" + re.escape(RES) + r"([^>]+)>", text)
    if not m:
        raise ValueError(f"no birthPlace/deathPlace triple in {path}")
    node, rel, place = m.groups()
    person = re.sub(r"__\d+$", "", node)
    labels = dict(re.findall(r"<" + re.escape(RES) + r"([^>]+)>\s+rdfs:label[^;]*?\"([^\"]+)\"@en", text))
    return person, rel, place, labels


def name(res: str, labels: dict) -> str:
    return labels.get(res) or unquote(res).replace("_", " ")


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--bpdp-dir", required=True)
    ap.add_argument("--out", required=True)
    ap.add_argument("--meta", required=True)
    args = ap.parse_args()
    claims, meta, seen = {}, [], Counter()
    for f in sorted(Path(args.bpdp_dir).rglob("*.ttl")):
        split, gold = f.parts[-3], f.parts[-2]
        person, rel, place, labels = parse(f)
        claim = TEMPLATE[rel].format(p=name(person, labels), o=name(place, labels)).replace("..", ".")
        seen[claim] += 1
        p_ent, o_ent = unquote(person), unquote(place)
        claims[claim] = {"Label": [gold == "True"], "Entity_set": [p_ent, o_ent],
                         "Evidence": {p_ent: [[rel]], o_ent: [["~" + rel]]},
                         "types": ["coll:model", "num1", "bd"]}
        meta.append((f"{split}/{gold}/{f.name}", split, gold, rel, p_ent, o_ent, claim))
    dup = [c for c, n in seen.items() if n > 1]
    for c in dup:  # same sentence twice (possibly with both labels): drop, it cannot be scored
        claims.pop(c)
    write_pickle(claims, args.out)
    with open(args.meta, "w", encoding="utf-8") as fh:
        fh.write("file\tsplit\tgold\trelation\tperson\tplace\tclaim\n")
        for row in meta:
            if row[-1] not in dup:
                fh.write("\t".join(row) + "\n")
    lab = Counter((m[1], m[2], m[3]) for m in meta if m[-1] not in dup)
    print(f"{len(claims)} claims ({len(dup)} duplicated sentences dropped)")
    for k, v in sorted(lab.items()):
        print("  ", k, v)


if __name__ == "__main__":
    main()
