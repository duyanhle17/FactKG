# K4 (partial, 1/12/2026): has anyone published the FactKG connectivity artifact?

**Question.** Does any paper that cites FactKG report that refuted claims can be detected from KG connectivity (substitute entities are chosen "outside 4-hops", FactKG §3.1.1)?

**Method.**
- Citers of FactKG (arXiv 2305.06590) were pulled from the Semantic Scholar Graph API on 1/12/2026: 130 papers (list in `k4_factkg_citers_s2.tsv`).
- OpenAlex reports 160 citers. The other ~30 were not checked because the keyless OpenAlex budget was exhausted.
- Positive controls: 9 of 11 known related papers appear in the list (ClaimPKG, FactGenius, Opsahl "Fact or Fiction", KG-GPT, DARE, FEVER 2026 Upadhyay et al., PGR, Fact-FOLX-KG, GraphCheck). Causal Walk and TrustFV do not appear; they may not cite FactKG.
- Screen: keyword match on title + abstract (shortcut, artifact, spurious, heuristic, bias, connectivity, leak, superficial, hard negative, contrast set, counterfactual, pitfall, flaw). 13 papers were flagged and their abstract passages were read. 12 papers have no abstract in S2; their titles were read.

**Result.** No title or abstract reports the connectivity artifact or the "outside 4-hops" rule as a shortcut.

Closest items:
- **FEVER 2026 (Upadhyay et al.).** Finds "number of connected components" is the most important XGBoost feature (Table 9), but does not link it to how claims were generated. This is known from the 23/11 reading.
- **DARE (Findings EMNLP 2026).** Mentions "biased evidence assessment that tends to overestimate supporting signals". This concerns program-generation methods, not dataset construction.
- **GRACE (arXiv 2611.27350).** Controlled evidence interventions for GraphRAG (severing support paths, type-compatible distractors, counterfactual entities). It is a related diagnostic method, but for question answering, not FactKG verification.
- **MHGCI (COLING 2025).** A path-based method with causal intervention, reporting SOTA on FactKG. It may itself benefit from the artifact.

**Limits.** This is an abstract-level screen of 130 of about 160 citers. "Not found" is not "nobody did it". Still to do:
- read the closest papers in full (FEVER 2026, DARE, MHGCI, ClaimPKG, PGR, Fact-FOLX-KG);
- check the ~30 citers missing from S2;
- search the KG fact-validation literature that does not cite FactKG (path-based fact checking, Syed et al. 2018).

**Precedent found outside FactKG citers.** The BirthPlace/DeathPlace (BD) dataset (Syed, Röder, Ngonga Ngomo, CIKM 2018, doi:10.1145/3269206.3269308) was built because "some fact-checking approaches only check if the subject and object have a relation to each other while the type of the relation ... is not always taken into account" (quoted from HybridFC, ISWC 2022, §5.1). So the relation-blind failure mode is known for older KG fact checkers. What is new here is that FactKG's construction rule produces it in neural verifiers trained on FactKG.
