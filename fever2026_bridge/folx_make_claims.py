"""Fact-FOLX-KG (Hao & Wu, ACL 2026; github.com/hydragon/FOLX, dataset/*.json) -> FactKG-format claims.

Each FOLX item has `claim`, `entities` (DBpedia 2015 resource names, as FactKG's Entity_set), `Label` (1/0),
`category` (Quant_Free, FOL_Quant, Counting_Quant, Counting_Comparison, Entity_Comparison) and FactKG-like `types`.
Output records: {"Label": [bool], "Entity_set": entities, "Evidence": {}, "types": ["num1", "folx:<category>", ...]}.
"num1" is added only so that the FactKG tooling (five_group) accepts the record; the FOLX category is the real group.
Claim texts that occur more than once are dropped (all copies), since the FactKG format is keyed by claim text.

  python folx_make_claims.py --json dev.json test.json --out folx_claims.pkl --meta folx_meta.tsv
"""
from __future__ import annotations

import argparse
import json
from collections import Counter
from pathlib import Path

from common import write_pickle


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--json", nargs="+", required=True, help="FOLX split files; the split name is the file stem")
    ap.add_argument("--out", required=True)
    ap.add_argument("--meta", required=True)
    args = ap.parse_args()

    items = []
    for f in args.json:
        for x in json.load(open(f, encoding="utf-8")):
            items.append((Path(f).stem, x))
    count = Counter(x["claim"] for _, x in items)
    claims, meta = {}, []
    for split, x in items:
        if count[x["claim"]] > 1:
            continue
        claims[x["claim"]] = {"Label": [bool(x["Label"])], "Entity_set": list(dict.fromkeys(x["entities"])),
                              "Evidence": {}, "types": ["num1", "folx:" + x["category"]] + list(x["types"])}
        meta.append((split, x["id"], x["category"], "True" if x["Label"] else "False",
                     "|".join(t for t in x["types"] if t in ("substitution", "negative")), x["claim"]))
    write_pickle(claims, args.out)
    with open(args.meta, "w", encoding="utf-8") as fh:
        fh.write("split\tid\tcategory\tgold\ttags\tclaim\n")
        for m in meta:
            fh.write("\t".join(str(v).replace("\t", " ").replace("\n", " ") for v in m) + "\n")
    dropped = sum(n for n in count.values() if n > 1)
    print(f"{len(items)} items, {dropped} dropped as duplicate claim text -> {len(claims)} claims")
    print("by split/category/gold:", Counter((m[0], m[2], m[3]) for m in meta).most_common())


if __name__ == "__main__":
    main()
