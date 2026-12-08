# Task 12A: End-to-end contract review pipeline

Connects every earlier piece into one run: raw contract text in, ranked review queue out.

Code: [`scripts/pipeline.py`](scripts/pipeline.py). Evaluation: [`scripts/evaluate_pipeline.py`](scripts/evaluate_pipeline.py). Validation results: [`results/pipeline/val/`](results/pipeline/val/).

## Run it

```powershell
python scripts/pipeline.py --input my_contract.txt                       # one or more .txt files or folders
python scripts/pipeline.py --input contracts/ --reviewer-alias Customer  # say which party we are
python scripts/pipeline.py --split val                                   # the 84 validation contracts
python scripts/evaluate_pipeline.py                                      # compare the val run with the annotations
```

The pipeline needs the trained model in `models/transformer_v1/`, which is gitignored. Train it with `scripts/train_transformer.py`, or copy the folder from a teammate. The validation run takes under 2 minutes on an M-series Mac.

`--reviewer-alias` is the party name or role of whoever is reviewing, for example `Customer` or `"Acme Corp"`. Without it, one-sided terms are read against the reviewer, as in Risk Rules v1. Pass it whenever you know it.

## Stages

| # | Stage | Code | What it does |
|---|---|---|---|
| 1 | Preprocess | `clean_text.clean_with_map` | Same cleaning as `prepare_cuad.py`: whitespace, page markers, dot leaders. Idempotent, so already-prepared contracts come out unchanged. |
| 2 | Chunk | `train_transformer.make_examples` | The baseline's 512-token, 64-overlap `bert-base-uncased` windows, exactly as at training time. |
| 3 | Classify | `TransformerClassifier`, `detect` | Fine-tuned BERT gives 41 probabilities per chunk. A category is detected in a contract when any chunk passes that category's validation-tuned threshold (`thresholds.json`). |
| 4 | Evidence | `find_evidence` | Inside the flagged chunks, picks up to 3 sentences that carry the category's cue words. Each comes with character offsets into the cleaned text. |
| 5 | Risk | `risk_rules.score_clause` | Low / Medium / High, rule id and rationale for the six categories with rules, read from the evidence sentences. |
| 6 | Contract score | `contract_triage.triage` | 0-100 score and priority (Critical, High, Needs human read, Medium, Low), ranked. |

The classifier's checkpoint is reproduced exactly. On the 2,317 validation chunks, the pipeline's probabilities match `results/transformer_v1/val_predictions.csv` within 0.0001.

### Why there is an evidence step

The classifier labels ~2,000-character chunks, but the risk rules are regular expressions written for a clause-length span. Over a whole chunk, a "terminate" in the breach clause next door can decide the Termination for Convenience level. So each flagged chunk is cut into sentences, and only the sentences that match the category's cue words go to the rules:

- A sentence must match the category's `must` cue, for example `assign|transfer|delegate` for Anti-Assignment.
- It is ranked by its distinct `boost` cues, for example `consent`, `prior written`, `void`.
- An `against` cue counts against a sentence: breach or insolvency for Termination for Convenience, "non-exclusive" for Exclusivity.
- Headings ("TERM AND TERMINATION", "2.1 Exclusivity and Territory.") are skipped: under 40 characters, or up to 8 words with no verb.
- If any candidate has a positive score, the zero-score ones are dropped. The rules keep the riskiest span, so a weak extra sentence can only add noise.
- If the classifier flags a category but no sentence qualifies, the clause stays detected and scores **Medium** under `EVIDENCE.none`. Low needs positive evidence ([RISK_DESIGN.md](RISK_DESIGN.md)).

On the 178 correctly detected validation clauses, rules run on the evidence sentences matched the annotated-span level far more often than rules run on whole flagged chunks:

| | Cap | Term. for Conv. | Change of Control | Anti-Assign. | Exclusivity | IP Ownership |
|---|---|---|---|---|---|---|
| Whole chunks to rules | 0.61 | 0.48 | 0.50 | 0.79 | 0.48 | 0.53 |
| Evidence sentences to rules | 0.84 | 0.71 | 0.83 | 0.97 | 0.90 | 0.76 |

## Outputs

Written to `results/pipeline/<split or "input">/`:

| File | One row is |
|---|---|
| `contract_scores.csv` | a contract: rank, priority, score, High/Medium/Low counts, drivers |
| `clause_risk.csv` | a contract and detected rule category: level, rule id, rationale, assumptions, facts, evidence text and offsets |
| `evidence.csv` | an evidence sentence: offsets, text, cue score, chunk and probability |
| `detections.csv` | a contract and detected category, all 41: best probability, threshold, flagged chunks |
| `chunk_predictions.csv` | a chunk: offsets and the 41 probabilities |
| `pipeline_output.json` | a contract, nested: score, clauses with evidence, categories not detected, other detected categories (for a UI or API) |
| `REPORT.md` | the review queue and a clause-by-clause table for the top 25 contracts |

## Validation results

Full tables: [`results/pipeline/val/EVALUATION.md`](results/pipeline/val/EVALUATION.md). The reference at each stage is what the same downstream code makes of the human annotations. Gold level is the rules on the annotated spans; gold priority is triage on those levels. So the numbers measure what the classifier and the evidence step lose, not the rules themselves; [Risk Validation](results/risk_validation/RISK_VALIDATION.md) covers the rules.

| Stage | Result (84 validation contracts) |
|---|---|
| Detection, six rule categories | micro precision 0.82, recall 0.82, F1 0.82. Anti-Assignment 0.98 and Cap on Liability 0.95; Termination for Convenience 0.61, Change of Control 0.63 and Exclusivity 0.65 are the weak spots |
| Evidence | on correctly detected clauses, an evidence sentence overlaps the annotated span 90% of the time |
| Clause level | 87% of correctly detected clauses get the gold level; 80% agreement over every contract × category, counting misses and false alarms |
| Contract priority | same band as gold triage for 74% of contracts, within one band for 98%; score Spearman 0.80 |
| Catching risky contracts | of 52 contracts that gold triage puts at Critical or High, the pipeline puts 47 there |

Held-out check: the evidence cue words were tuned on validation, so `evaluate_pipeline.py` also runs the evidence step on the **train** split. It treats the chunks that hold an annotated span as flagged. Level agreement there is 0.856, against 0.871 on validation, so the cues are not overfit to validation.

## Limits and next steps

- **Classifier misses drive most errors.** 36 of the 177 clauses whose annotated spans score High or Medium are not detected (Unknown), and 40 false alarms get a level. Termination for Convenience, Change of Control and Exclusivity need better detection first.
- **Thresholds and cue words were both chosen on validation**, so these numbers are a little optimistic. Run once on the test split (`--split test`) only for the final report.
- **IP Ownership Assignment evidence** lands on the annotated span only 66–71% of the time. IP clauses are often split across a definition and an assignment sentence, so more context may be needed.
- **Input is plain text.** PDF or Word contracts need text extraction before `--input`.
- The triage weights and the "Needs human read" cut-off are still team judgment ([CONTRACT_TRIAGE_STRATEGY.md](CONTRACT_TRIAGE_STRATEGY.md)). Its "wire in the classifier's detections" step is now done.
