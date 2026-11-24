# Paper skeleton (draft 0, 23/11/2026)

*Khung để điền dần. Mỗi mục ghi: luận điểm, bằng chứng cần có, trạng thái. `[MEASURED-DEV]` = đã đo trên dev (file kết quả có thật). `[TO RUN: Kx]` = chưa chạy, xem kế hoạch trong [DINH_HUONG_Q1_20261123.md](DINH_HUONG_Q1_20261123.md). Không điền số nào chưa có file kết quả.*

**Working title options** (plain, no coined names):

- *Connectivity Is Not Verification: A Label Shortcut in FactKG and a Contrast Set to Measure It*
- *When the Path Is the Label: Graph-Distance Artifacts in Knowledge-Graph Fact Verification*

---

## Abstract (template)

FactKG is the standard benchmark for claim verification over knowledge graphs. Its refuted claims are created by substituting an entity that lies more than four hops away from the claim's other entities. We show that this makes graph connectivity a near-perfect proxy for the label: a rule with no learned parameters, which predicts SUPPORTED iff all claim entities are linked within two hops, reaches [X]% on multi-hop and [Y]% on conjunction claims of the test set [TO RUN: K1] (94.7% and 97.0% on dev [MEASURED-DEV]). Methods that add multi-hop paths gain most on claims where connectivity already agrees with the label. We build a contrast set of [N] minimally edited refuted claims whose entities remain connected [TO RUN: K2], on which [models] drop from [A]% to [B]% [TO RUN: K3]. Training with same-endpoint, wrong-relation paths [TO RUN: GPU] recovers [C] points on the contrast set while keeping [D]% on the original test. [Second dataset sentence, TO RUN.]

## 1. Introduction

One paragraph each:

1. KG fact verification and FactKG; recent gains concentrate on multi-hop claims (cite Opsahl 2024, FEVER 2026, PGR, DARE, TrustFV, ClaimPKG).
2. The construction rule (FactKG Sec. 3.1.1, outside-4-hops substitution) and why it lets "is there a short path?" stand in for "is the claim supported?". State plainly that "no path ⇒ refuted" is valid; the problem is that refuted claims almost never *have* a short path.
3. Evidence preview: one-bit rule; hybrid without training equals a retrained bridge model on dev [MEASURED-DEV]; prior work saw connected-component counts as the top feature but read it as a property of the task (FEVER 2026, Table 9).
4. Contributions, one sentence each, each mapped to a section and a table:
   - C1. Diagnosis of the connectivity shortcut, with per-type and per-construction breakdown (Sec. 3, Tables 1–2).
   - C2. A validated contrast set that breaks the shortcut (Sec. 4, Table 3).
   - C3. Re-evaluation of [k] system families on it (Sec. 5, Table 4).
   - C4. A training recipe with path-level hard negatives, ablated component by component (Sec. 6, Table 5).

## 2. Related work

- **KG fact verification:** FactKG, Opsahl 2024, FEVER 2026, KG-GPT, FactGenius, ClaimPKG, PGR, DARE, TrustFV, Fact-FOLX-KG.
- **Path-based fact checking:** Ciampaglia et al. 2015, PredPath (Shi & Weninger 2016), Knowledge Stream (Shiralkar et al. 2017). Our bridge retrieval is an instance of this idea; we do not claim it as new.
- **Dataset artifacts and contrast sets:** Schuster et al. 2019, Gardner et al. 2020, NEI construction artifacts (Findings 2026), debiasing for multi-hop FV (Causal Walk, CrossAug, counterfactual debiasing).
- **Easy negatives in graph learning:** link prediction with distant random negatives (Li et al. 2023, HeaRT), triple classification hard negatives (CoDEx). Same mechanism in a different task.

## 3. The connectivity shortcut in FactKG

- 3.1 How FactKG builds refuted claims (quote Sec. 3.1.1, 3.1.2, 3.1.4).
- 3.2 Connectivity features: direct edge, 2-hop bridge, 3-hop only, unlinked; computed from `Entity_set` and DBpedia only, no labels or gold evidence.
- 3.3 Results.

**Table 1. Connectivity-only rules vs. trained models (dev, test).**

| System | One-hop | Multi-hop | Conj. | Exist. | Neg. | Overall |
|---|---:|---:|---:|---:|---:|---:|
| FEVER BERT one-hop (dev) | 94.46 | 77.36 | 95.95 | 96.77 | 91.29 | 90.06 [MEASURED-DEV] |
| Bridge BERT, retrained (dev) | 95.68 | 93.90 | 97.34 | 97.53 | 89.10 | 94.92 [MEASURED-DEV] |
| RULE (dev) | 87.12 | 94.71 | 96.97 | 51.94 | 31.04 | 81.79 [MEASURED-DEV] |
| HYBRID, no training (dev) | 94.50 | 94.57 | 96.90 | 96.77 | 91.29 | 94.99 [MEASURED-DEV] |
| Same four rows on test | | | | | | [TO RUN: K1] |

**Table 2. Share of claims linked within two hops, by label and construction.** [MEASURED-DEV]: multi-hop True 92.8% vs. substituted False 2.5%; conjunction 96.2% vs. 1.5%; one-hop 100% vs. 25.4% (relation substitution keeps entities linked).

**Figure 1.** P(SUPPORTED) for multi-hop claims by connectivity class: direct 80.7%, 2-hop 72.7%, 3-hop only 16.1%, unlinked 0.5% [MEASURED-DEV].

## 4. A contrast set that keeps connectivity but breaks the claim

- 4.1 Construction: from dev claims with gold evidence; replace entity B by same-type B' that is linked to A within two hops through a different relation chain, while the gold chain does not reach B'. Surface-form replacement in the claim text; bidirectional NLI filter as in FactKG.
- 4.2 Validation: two annotators on [200] pairs, agreement [κ] [TO RUN: K2]; error categories.
- 4.3 Statistics: size, hop length, relation types; development half vs. locked half (locked half evaluated once).

**Table 3.** Contrast-set statistics and annotation agreement. [TO RUN: K2]

## 5. Re-evaluating KG verifiers

Systems (one row per family): claim-only BERT; BERT one-hop (FEVER/Opsahl setting); bridge BERT; one LLM pipeline with public code (KG-GPT, ClaimPKG or TrustFV); RULE and HYBRID as references.

**Table 4.** Accuracy on original refuted claims vs. contrast refuted claims vs. paired consistency (both members of a pair correct). [TO RUN: K3, GPU for LLM]

Also report the existing informative subset [MEASURED-DEV]: multi-hop claims linked but refuted (n=50): FEVER 70.0, bridge 70.0; unlinked but supported (n=138): FEVER 75.4, bridge 51.4.

## 6. Training with path-level hard negatives

- 6.1 Recipe: inject bridges for every claim as in the bridge model, plus same-endpoint paths with a relation chain that does not match the claim, labelled as evidence for REFUTED.
- 6.2 Ablations over the simplest strong baseline (FEVER BERT one-hop): + bridges; + hard negatives; relation names masked; random bridge order; number of bridges 3/5/10.
- 6.3 Three seeds each; mean ± std; paired McNemar vs. baseline.

**Table 5.** Original test vs. contrast set, per ablation. [TO RUN: GPU]

## 7. Beyond FactKG

One second KG dataset: Fact-FOLX-KG (after checking how its refuted claims are generated) or claims derived from multi-hop KGQA (KGQAGen-10k on Wikidata), with negatives we control. [TO RUN]

## 8. Analysis

- Does the model read relation names? Masking probe (K5).
- Negation: why the bridge model loses on negation (dev −2.2 points [MEASURED-DEV]).
- Error cases with real claims (Apollo 12 / Ashgabat examples from the 18/11 report).

## 9. Limitations (draft list)

- Contrast set is built from dev because test has no gold evidence.
- Closed-world assumption: a chain missing from DBpedia is treated as false; mitigated by annotation, not removed.
- Gold `Entity_set` used throughout, as in prior FactKG work; entity linking errors are out of scope unless Sec. 7 adds them.
- English, DBpedia 2015.

## Appendix checklist

- Exact construction quotes from FactKG; bridge retrieval parameters (`max_degree` 500,000, 3-hop budget 2,000,000 edge visits).
- All seeds, all runs including failed ones; number of times each test set was evaluated.
- Code and contrast set release, license check (FactKG is CC BY-NC-SA 4.0, so derived data inherits it).
