# Contract Review: Finding the Clauses That Matter

AI-assisted contract triage for **Accenture**, built by the Break Through Tech AI Studio Fall 2026 team. The pipeline reads a contract, finds the important clauses, shows the exact text as evidence, rates each clause Low / Medium / High risk with the rule behind the rating, and ranks contracts so reviewers know which to open first.

---

### 👥 **Team Members**

| Name | GitHub Handle | Contribution |
|---|---|---|
| Shruti Chougule | @shrutidc | EDA notebook and category profile, error analysis, experiment log (ensemble experiment), contract triage score and priority strategy |
| Kirollos Shafik | @keroshafik15 | Chunking and transformer-setup notebooks, risk design table |
| Aldo Cortes | @cortez1017 | CUAD familiarity notebook and data dictionary, multi-label BERT training, risk buckets, advisor review and rule fixes |
| Sai Kaung San | @SaiChen22 | Stratified train/validation split, threshold experiments, Risk Rules v1 engine |
| Hema Mekala | @hpmekaa | TF-IDF + logistic regression baseline, fine-tune transformer model, end-to-end pipeline |
| Caleb Mandapat | @Mereki | Contract text cleaning and standardized annotations, transformer vs baseline evaluation, risk validation |

Contributions are summarized from the commit and pull request history. Please correct anything that is missing or wrong.

**Challenge Advisor:** Hetal Jetani (Accenture) · **AI Studio Coach:** Parth Dali (Break Through Tech)

---

## 🎯 **Project Highlights**

- Built an end-to-end pipeline from raw contract text to a ranked review queue: clean, chunk, detect clauses (fine-tuned BERT), show evidence, score risk (explainable rules), and prioritize the contract.
- On the 84 held-out validation contracts, detection over the six risk-scored clause types reaches **0.82 micro F1**, and the pipeline puts 47 of the 52 contracts that gold triage marks Critical or High in those two bands.
- Averaging a TF-IDF baseline with BERT beat both on held-out validation: chunk macro F1 **0.531** vs 0.503 (baseline) and 0.481 (BERT), and contract-level micro F1 **0.833**.
- Every risk rating carries its rule id and a one-sentence rationale, so a reviewer can see why a clause was flagged.
- The test split is held back for the final evaluation; the numbers below are validation results.

---

## 👩🏽‍💻 **Setup and Installation**

```powershell
git clone <this repository>
cd Accenture-1M-contract-review-challenge
pip install -r requirements.txt
```

The raw CUAD files are already in [`data/cuad/`](data/cuad/). To build the
cleaned dataset:

```powershell
python scripts/prepare_cuad.py    # writes data/processed/
python -m pytest                  # checks that every annotation span survived
```

Then load it from Python:

```python
from scripts.load_dataset import load_clauses

clauses = load_clauses(split="train")   # contract_id, text, category, annotations, ...
```

[`DATA_CONTRACT.md`](DATA_CONTRACT.md) describes each output file, the
cleaning rules, and how the annotation offsets are kept valid.
[`.github/workflows/tests.yml`](.github/workflows/tests.yml) runs the unit
tests on GitHub for every push and pull request.

### Review a contract end to end

With the trained model in `models/transformer_v1/` (see
`scripts/train_transformer.py`), one command takes raw contract text to a
ranked review queue: preprocessing → chunking → classifier → evidence → risk
→ contract score.

```powershell
python scripts/pipeline.py --input my_contract.txt --reviewer-alias Customer
python scripts/pipeline.py --split val          # all validation contracts
python scripts/evaluate_pipeline.py             # compare the val run with the annotations
```

[`PIPELINE.md`](PIPELINE.md) describes each stage, the output files and the
validation results.

---

## 🏗️ **Project Overview**

This project is part of the Break Through Tech AI Program. Our host company, Accenture, asked how AI can help legal and procurement teams who review thousands of contracts a year to find the few clauses that carry real risk. Reviewers read every page of a long contract to find a sentence such as what happens if the company is acquired, and a missed clause can be costly.

The prototype is a decision aid for reviewers, not a replacement for them. It works on the public CUAD dataset and focuses on helping a reviewer open the right contracts first, with evidence they can check. [Challenge-Project-Overview.md](Challenge-Project-Overview.md) has the full brief, success criteria and milestones.

### Why not just use an LLM?

An LLM is the obvious first idea, and we are not saying it is bad. We chose not to rely on it for every step, for three reasons:

- **Cost:** an LLM is paid for by the word, and contracts are long (median about 32,000 characters, longest about 300,000). Every re-review after an edit or renewal is paid for again.
- **Data stays in-house:** contracts hold pricing, deal terms and merger plans, and sending them to an outside AI service is a dealbreaker for many clients.
- **Trust:** an LLM can answer differently on the same contract twice, and sound confident while wrong. "The AI said so" does not explain why a clause was flagged.

So machine learning does the step it is best at here, finding the clauses. Plain, readable rules then rate the risk, and experts (a lawyer, or an LLM) only look at what was flagged.

### Business impact

- **Triage:** reviewers open the riskiest contracts first instead of reading them in order.
- **Consistency:** every contract is checked against the same standard, and each rating shows its rule and reason.
- **Reusable:** one pipeline can be reused across many clients' contract reviews.

```
contract text → clean → chunk → detect clauses → show evidence → score risk → prioritize contract
                                  (BERT)          (sentences)     (rules)      (score + priority)
```

---

## 📊 **Data Exploration**

- **Dataset:** [CUAD](https://www.atticusprojectai.org/cuad), 510 commercial contracts with 13,823 expert-annotated clause spans across 41 clause categories. Raw files are in [`data/cuad/`](data/cuad/).
- **Preparation:** text is cleaned (whitespace, page markers, dot leaders; about 3.75% of characters removed) and every annotation is remapped to the cleaned text. See [DATA_CONTRACT.md](DATA_CONTRACT.md).
- **Splits:** by contract, never by clause: 323 train / 84 validation / 102 test, with one duplicate excluded. A check confirms no contract appears in two sets.
- **Chunking:** BERT reads 512 tokens at a time, so contracts are split into 512-token chunks with 64 tokens of overlap (7,944 train and 2,317 validation chunks).
- **Class imbalance:** for the priority clause types only about 2 to 6% of chunks contain the clause (about 2% across all 41), so accuracy is misleading. We report precision, recall and F1 per category.
- Notebooks: [`eda.ipynb`](notebooks/eda.ipynb), [`multilabel_imbalance.ipynb`](notebooks/multilabel_imbalance.ipynb), [`chunking.ipynb`](notebooks/chunking.ipynb), [`cuad_familiarity.ipynb`](notebooks/cuad_familiarity.ipynb).

---

## 🧠 **Model Development**

**Clause detection**
- **Baseline:** TF-IDF + logistic regression, one model per clause type ([`scripts/baseline_tfidf.py`](scripts/baseline_tfidf.py)).
- **Transformer:** `bert-base-uncased` fine-tuned for multi-label classification, 41 sigmoid outputs, BCE loss with `pos_weight` set to the square root of negatives over positives, 6 epochs, learning rate 3e-5 for the encoder and 1e-3 for the classifier head, and a fresh random 25% of empty chunks each epoch ([`scripts/train_transformer.py`](scripts/train_transformer.py)).
- **Thresholds:** tuned per category on validation, then checked with held-out thresholds (fit on other contracts).
- **Tuning log:** [results/EXPERIMENT_LOG.md](results/EXPERIMENT_LOG.md).

**Risk scoring**
- An explainable rule engine ([`scripts/risk_rules.py`](scripts/risk_rules.py)) for six clause types: Cap on Liability, Termination for Convenience, Change of Control, Anti-Assignment, Exclusivity and IP Ownership Assignment. Design in [RISK_DESIGN.md](RISK_DESIGN.md) and [RISK_BUCKETS.md](RISK_BUCKETS.md).
- A clause the rules cannot read becomes Medium, and a clause type that was not detected is Unknown, never Low.
- **Contract triage:** a 0 to 100 score from level points times clause weights, and a priority of Critical, High, Needs human read, Medium or Low ([CONTRACT_TRIAGE_STRATEGY.md](CONTRACT_TRIAGE_STRATEGY.md)). The weights and cut-offs are team judgment, not Accenture rules.

---

## 📈 **Results & Key Findings**

**Clause detection** (held-out validation; thresholds fit on other contracts):

| Model | Chunk micro F1 | Chunk macro F1 | Contract micro F1 | Contract macro F1 |
|---|---|---|---|---|
| TF-IDF baseline | 0.628 | 0.503 | 0.808 | 0.644 |
| BERT | 0.623 | 0.481 | 0.801 | 0.638 |
| **50/50 blend** | **0.667** | **0.531** | **0.833** | **0.666** |

- BERT did not clearly beat the baseline, but the two make different mistakes, so averaging them beats both.
- Training setup mattered most: changing the learning rates, epochs and empty-chunk sampling raised macro average precision from 0.415 to 0.514. Per-category thresholds looked best on validation but did not hold up on unseen contracts.
- **Where it fails** ([results/ERROR_ANALYSIS.md](results/ERROR_ANALYSIS.md)): positive chunks where the clause is cut by a chunk edge are missed far more often (53% for BERT and 61% for the baseline, vs about 28% when the clause is fully inside). Weak categories include IP Ownership Assignment, Termination for Convenience, Exclusivity and Minimum Commitment.

**Risk scoring**
- On 36 validation clauses, the rules agreed exactly with a team reviewer on 55.6% (Spearman 0.66), and 15 of 16 disagreements were the rules rating the clause riskier. Reviewer labels are a team draft; the advisor's own labels are pending ([results/advisor_review/ADVISOR_REVIEW.md](results/advisor_review/ADVISOR_REVIEW.md), [results/risk_validation/RISK_VALIDATION.md](results/risk_validation/RISK_VALIDATION.md)).

**End-to-end pipeline** ([PIPELINE.md](PIPELINE.md)), 84 validation contracts:

| Stage | Result |
|---|---|
| Detection, six rule categories | micro F1 0.82 (best: Anti-Assignment 0.98 and Cap on Liability 0.95; weakest: Termination for Convenience 0.61, Change of Control 0.63, Exclusivity 0.65) |
| Evidence | an evidence sentence overlaps the annotated span 90% of the time |
| Clause level | 87% of correctly detected clauses get the reference level |
| Contract priority | same band as reference triage for 74% of contracts, within one band for 98% |
| Catching risky contracts | 47 of 52 reference Critical or High contracts land in Critical or High |

---

## 🚀 **Next Steps**

- **Limitations:** classifier misses drive most pipeline errors; the rules over-flag and are only checked against a team-drafted reviewer set; thresholds and evidence cue words were tuned on validation, so results are a little optimistic; input is plain text only.
- **With more time:** better chunking and overlap, merging neighboring chunk predictions, calibrating model confidence, longer training on a GPU, and an unweighted-loss comparison and chunk-size experiments (both still open).
- **Risk layer:** get the advisor's own labels, confirm the triage weights and Critical cut-off, and extend the rules from six clause types toward all 41.
- **Final evaluation:** run the pipeline once on the test split (`--split test`) for the final report only.
- **Stretch ideas:** span extraction, a trained risk model benchmarked against the rules, LLM-written clause explanations, a Streamlit or Gradio demo.

---

## 📝 **License**

No license has been chosen yet. To be agreed with our Challenge Advisor before the repository is shared externally.

---

## 📄 **References**

- Hendrycks, D., Burns, C., Chen, A., and Ball, S. (2021). *CUAD: An Expert-Annotated NLP Dataset for Legal Contract Review.* NeurIPS Datasets and Benchmarks. Dataset from [The Atticus Project](https://www.atticusprojectai.org/cuad).
- Devlin, J., Chang, M., Lee, K., and Toutanova, K. (2019). *BERT: Pre-training of Deep Bidirectional Transformers for Language Understanding.*

---

## 🙏 **Acknowledgements**

Thank you to Accenture and our Challenge Advisor Hetal Jetani for the challenge and guidance, our AI Studio Coach Parth Dali for weekly feedback, and Break Through Tech for the program.
