# Training FEVER and P2 on Fact-FOLX-KG: plan fixed before the run (9/12/2026)

## Data
- Fact-FOLX-KG (Hao & Wu, ACL 2026), `github.com/hydragon/FOLX`, `dataset/{train,dev,test}.json`.
- Converted with `folx_make_claims.py --split-dir`.
  - Claim texts that occur more than once in any split are dropped: 60 items.
  - Result: train 31,491, dev 6,106, test 6,164 claims.
  - No claim text is in two splits.
- Inputs: `folx_inputs.sh`.
  - One-hop subgraphs and bridges come from the same code as for FactKG (`k2_make_inputs.py`).
  - P2 input = one-hop + at most 5 bridges (`build_injected.py --max-paths 5`).

## Recipe (changed 9/12 at the user's request, before any FOLX run: one run instead of 10 + 2 controls)
- One run: P2 input, seed 57.
- Model and schedule:
  - bert-base-uncased, AdamW, LR 2e-5;
  - linear schedule with 50 warmup steps, stepped every batch;
  - batch 32, fp16 autocast.
- Epochs: at most 10. Keep the checkpoint with the best dev accuracy. Stop early after 3 epochs with no dev gain, the upstream default used in every FactKG run.
- What the FOLX paper reports for its BERT: 3 epochs, best dev checkpoint, no LR or batch size.
- Why LR 2e-5 and batch 32: a standard BERT fine-tuning setting, picked without looking at FOLX data.
- Our FactKG runs (batch 4, LR 5e-6, scheduler stepped once per epoch) are not reused here:
  - with that schedule, LR is 0 in epoch 1 and reaches at most 18% of the nominal value by epoch 10;
  - FOLX train is about 36% of FactKG train.
- Test accuracy is not used for any choice.
- Possible later runs (same script, `RUNS=...`):
  - FEVER one-hop on FOLX, needed for "do bridges help on FOLX";
  - seeds 43 and 44;
  - a FactKG control with this recipe.

## Questions and decision rules

### Q1. Accuracy on FOLX test (descriptive)
- Report overall and per-category accuracy for P2-FOLX (one seed).
- Reference: the paper's BERT with evidence, 70.12 overall (Quant-Free 92.25).
  - Their evidence is the triples directly connected to the entities, close to but not identical to our one-hop input.
- No claim about bridges until a FEVER-FOLX run exists. Then the rule is: P2 > FEVER at all 3 seeds, and McNemar p < 0.05 at 2 or more seeds.

### Q2. Does training on linked negatives remove the connectivity habit? (primary)
- Subset: FOLX test FOL_Quant claims with gold False and at least one entity pair.
- Linked effect = P(pred True | all pairs linked within 2 hops) − P(pred True | not all linked).
  - FOL_Quant is the only category with enough linked and unlinked False claims, and no FactKG-like construction.
  - On dev + test, the FactKG checkpoints show 33.8 vs 77.3% accuracy for P2 s57: an effect of about 43 points.
- Thresholds for the FOLX-trained model (one seed, so any reading is provisional):

  | Linked effect | Reading |
  |---|---|
  | ≤ 15 points | the habit goes away when the training data has linked negatives |
  | ≥ 30 points | the habit persists |
  | between | partial |

- The same effect is computed for the FactKG checkpoints (old seeds) on the same test claims.
- Quant_Free and Counting_Comparison are reported as secondary subsets, with no rule.

### Q3. Transfer back to FactKG (exploratory, no rule)
- FOLX-trained models are scored on:
  - FactKG test;
  - the K2 contrast set (222 gold-False claims whose entities are linked).
- Compare with the FactKG-trained models.
- Report accuracy on FactKG gold-True claims as well, so that "predicts False more often" is not read as a fix.
