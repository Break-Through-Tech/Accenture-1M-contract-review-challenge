# End-to-end pipeline evaluation (val)

84 val contracts, run from cleaned text through the classifier, evidence step, risk rules and triage. Each stage is compared with what the same downstream code makes of the annotated spans, so differences come from the classifier and the evidence step, not from the rules.

## 1. Detection (contract level, six rule categories)

| category | gold | detected | tp | fp | fn | precision | recall | f1 |
|---|---|---|---|---|---|---|---|---|
| Cap on Liability | 49 | 44 | 44 | 0 | 5 | 1.0 | 0.898 | 0.946 |
| Termination for Convenience | 34 | 35 | 21 | 14 | 13 | 0.6 | 0.618 | 0.609 |
| Change of Control | 19 | 19 | 12 | 7 | 7 | 0.632 | 0.632 | 0.632 |
| Anti-Assignment | 64 | 64 | 63 | 1 | 1 | 0.984 | 0.984 | 0.984 |
| Exclusivity | 30 | 35 | 21 | 14 | 9 | 0.6 | 0.7 | 0.646 |
| IP Ownership Assignment | 20 | 21 | 17 | 4 | 3 | 0.81 | 0.85 | 0.829 |
| All six (micro) | 216 | 218 | 178 | 40 | 38 | 0.817 | 0.824 | 0.82 |

## 2. Evidence and clause level, on correctly detected clauses

`evidence_on_gold_span`: an evidence sentence overlaps an annotated span. `level_matches_gold`: the pipeline's level equals the level of the annotated spans.

| category | correct_detections | evidence_found | evidence_on_gold_span | level_matches_gold |
|---|---|---|---|---|
| Cap on Liability | 44 | 1.0 | 0.955 | 0.841 |
| Termination for Convenience | 21 | 1.0 | 0.762 | 0.714 |
| Change of Control | 12 | 1.0 | 1.0 | 0.833 |
| Anti-Assignment | 63 | 1.0 | 1.0 | 0.968 |
| Exclusivity | 21 | 0.905 | 0.762 | 0.905 |
| IP Ownership Assignment | 17 | 0.941 | 0.706 | 0.765 |
| All six | 178 | 0.983 | 0.904 | 0.871 |

## 3. Clause level, every contract x category

Rows are the gold level, columns the pipeline's; Unknown = not detected / not annotated. Exact agreement: **0.800**.

| gold | High | Medium | Low | Unknown |
|---|---|---|---|---|
| High | 54 | 6 | 0 | 18 |
| Medium | 6 | 72 | 3 | 18 |
| Low | 4 | 4 | 29 | 2 |
| Unknown | 24 | 15 | 1 | 248 |

## 4. Contract priority

- Same priority as the gold-span triage: **0.738**; within one band: 0.976.
- Contract score: Spearman 0.799 with the gold-span score; mean absolute difference 9.1 points.
- Of 52 contracts the gold spans put at Critical or High, the pipeline puts 47 there too.

Rows gold priority, columns pipeline priority:

| priority_gold | Critical | High | Needs human read | Medium | Low |
|---|---|---|---|---|---|
| Critical | 2 | 2 | 0 | 0 | 0 |
| High | 4 | 39 | 4 | 1 | 0 |
| Needs human read | 0 | 6 | 18 | 3 | 0 |
| Medium | 0 | 1 | 1 | 3 | 0 |
| Low | 0 | 0 | 0 | 0 | 0 |

## 5. Held-out check of the evidence step (train split)

The evidence cue words were tuned on validation. Here the chunks holding an annotated span are treated as flagged, so this measures the evidence step alone on contracts it was not tuned on.

| category | clauses | evidence_found | evidence_on_gold_span | level_matches_gold |
|---|---|---|---|---|
| Cap on Liability | 182 | 0.967 | 0.923 | 0.769 |
| Termination for Convenience | 119 | 0.983 | 0.916 | 0.739 |
| Change of Control | 76 | 0.908 | 0.789 | 0.855 |
| Anti-Assignment | 238 | 0.992 | 0.975 | 0.958 |
| Exclusivity | 117 | 0.957 | 0.829 | 0.923 |
| IP Ownership Assignment | 80 | 0.862 | 0.662 | 0.825 |
| All six | 812 | 0.959 | 0.885 | 0.856 |

## Reading these numbers

- The classifier's per-category thresholds were also picked on validation, so detection here is slightly optimistic; the test split is kept for the final score.
- Gold levels are the rules applied to annotated spans, not an advisor's judgment; agreement with people is in results/risk_validation/.
