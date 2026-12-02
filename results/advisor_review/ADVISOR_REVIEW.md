# Advisor Review: validation set and model-vs-reviewer disagreements

Task 10B. Compares the buckets from Risk Rules v1 (`scripts/risk_rules.py`) with a human reading of the same clauses against [RISK_DESIGN.md](../../RISK_DESIGN.md).

> **Status:** the reviewer labels below are a **team draft**, not advisor labels yet. The `advisor_bucket` column is empty and ready for the advisor. As soon as it is filled in, `python scripts/advisor_review.py compare` uses the advisor's label for that row instead of the draft, and every number here updates.

## The validation dataset

`review_set.csv`: 36 clauses, 6 per category, from the **val** split (the test split is never touched). Each row is one contract and category, with all of its gold spans.

- **Sampling.** Up to two clauses per rule level per category, fixed seed (7), so each category has High, Medium and Low examples where they exist. The set was drawn on Nov 29, just before Risk Rules v1 merged, using a provisional scorer. The rows and ids are now frozen so future rule changes are scored on the same 36 clauses.
- **Gold spans, not model predictions.** This isolates the risk rules from classifier mistakes. The pipeline (12A) feeds classifier spans through the same `score_clause` call.
- **Columns for the reviewer:** `advisor_bucket` (Low / Medium / High) and `advisor_note`. `draft_bucket` and `draft_note` hold the team draft, labelled from the clause text and the design table.
- **Reviewer side.** Like the rules (no `reviewer_aliases`), the draft treats a one-sided term as against us, unless the clause is plainly harmless whichever side we are on.

### Asking the advisor

Send `review_set.csv` (or paste the `evidence` column into a sheet). For each row: is it Low, Medium or High for the party reviewing the contract, and why, in one line. About 20–30 minutes. Rows R01, R28, R31, R32 and R33 are the most useful to get a second opinion on (see below).

## Results (rules vs team draft)

`python scripts/advisor_review.py compare` writes `comparison_summary.json`, `agreement_by_category.csv`, `confusion.csv`, `disagreements.csv` and `comparison.csv`.

| Metric | Value |
|---|---|
| Clauses reviewed | 36 |
| Exact bucket agreement | 20 / 36 = **55.6%** |
| Spearman correlation (rule level vs reviewer level) | **0.66** (p < 0.001) |
| Rule higher than reviewer | 15 |
| Rule lower than reviewer | 1 |
| Off by two buckets (High vs Low) | 1 |
| Unreadable clauses (rule fell back to Medium) | 4 |

**Confusion (rows = rules, columns = reviewer)**

| | Low | Medium | High |
|---|---|---|---|
| **Low** | 4 | 1 | 0 |
| **Medium** | 5 | 8 | 0 |
| **High** | 1 | 9 | 8 |

**By category**

| Category | Agree | Rule higher | Rule lower | Agreement |
|---|---|---|---|---|
| Termination for Convenience | 6/6 | 0 | 0 | 100% |
| Anti-Assignment | 5/6 | 0 | 1 | 83% |
| Change of Control | 4/6 | 2 | 0 | 67% |
| Cap on Liability | 3/6 | 3 | 0 | 50% |
| Exclusivity | 1/6 | 5 | 0 | 17% |
| IP Ownership Assignment | 1/6 | 5 | 0 | 17% |

The ranking is decent (0.66) but the buckets are shifted up: the rules almost never under-call risk, they over-call it. For a triage tool that is the safer mistake, but at this rate about 40% of flagged clauses would be false alarms for a reviewer.

## Disagreements, grouped by cause

**1. Exclusivity: no-exit read as lock-in (R26, R27, R28, R29, R30, all rule High).** EXC-H1 fires whenever the span shows no minimums or exit. But narrow or short exclusivity (R26 is one year and covers "same or similar promotions" only; R27 is repair of listed parts) reads as Medium, and R28 isn't really a restriction at all (an efforts clause about getting licences from contractors). → Add a "narrow scope" check (named products, listed items, "same or similar") that caps EXC-H1 at Medium, and look up the term length from the contract's Expiration Date / Renewal Term spans.

**2. IP Ownership: "no reservation" read as "owns everything" (R31, R32, R35, R36 rule High; R33 rule Medium).** IP-H2 fires when the span doesn't mention keeping background IP. R32 says nothing about background IP either way, which the design table doesn't cover (the draft called it Medium, the rules High; worth asking the advisor). R31 is a balanced split where each side owns inventions tied to its own technology, R35 only transfers regulatory filings, and R36 *does* exclude the vendor's base formula and know-how, worded as "excluding ... general know-how", which `_EXISTING_IP_RE` misses. R33 is a licensee handing back rights in the licensor's own trademark, which is normal. → Add `know-how`, `base`, `independently developed` to the existing-IP pattern; treat "each party shall own" as mutual; treat trademark/brand assignment back to the licensor as Low.

**3. Unreadable clauses default to Medium, reviewer says Low (R02, R05, R15, R16).** R02 and R05 are plain mutual exclusions of consequential damages. R15 says a change of control is *not* an assignment (good for us), and R16 is a free-assignment clause tagged as Change of Control. The Medium default is a deliberate choice, but these four are clearly benign. → Add CAP-L2 "mutual consequential-damages exclusion, no cap" and extend COC-L3 to catch "shall not be considered an assignment".

**4. Cap on Liability: one-sided read without context (R01 rule High).** CAP-H2 picked up "CPDC's maximum liability shall be no greater than ..." and read it against us, but the rest of the evidence is a mutual exclusion. Needs `reviewer_aliases` to settle; a good one for the advisor.

**5. Anti-Assignment: one-sided carve-out read as free transfer (R24 rule Low, reviewer Medium).** Consent can't be unreasonably withheld, but only CPDC gets the successor carve-out. Same root cause as the ASG-L1 bug in [RISK_BUCKETS.md](../../RISK_BUCKETS.md): the free-transfer check doesn't look at which party the exception is for.

Not a disagreement, but worth noting: **R06** (rule High, draft High) is the one place where a "neither party" sentence and a one-sided cap appear together. The rules got it right here because CAP-H2 reads the cap sentence. The earlier provisional scorer got this one wrong.

## After the risk-rules fixes

The tables above are Risk Rules v1. The `risk-rules-fixes` branch fixes causes 3 and 5 and part of cause 2, plus the ASG-L1 bug from [RISK_BUCKETS.md](../../RISK_BUCKETS.md). The result files in this folder now hold the fixed numbers.

| Metric | v1 | Fixed |
|---|---|---|
| Exact bucket agreement | 55.6% | **69.4%** (25 / 36) |
| Spearman correlation | 0.66 | **0.73** |
| Rule higher than reviewer | 15 | 11 |
| Rule lower than reviewer | 1 | 0 |
| Unreadable clauses (fell back to Medium) | 4 | 1 |

| Category | v1 | Fixed |
|---|---|---|
| Termination for Convenience | 100% | 100% |
| Anti-Assignment | 83% | 100% |
| Change of Control | 67% | 83% |
| Cap on Liability | 50% | 83% |
| IP Ownership Assignment | 17% | 33% |
| Exclusivity | 17% | 17% |

What changed in `scripts/risk_rules.py` (tests in `tests/test_risk_rules_fixes.py`):
- **ASG-L1:** the affiliate/successor word has to follow an exception cue (`except`, `provided`, `may assign` ...) within 250 characters, judged by the nearest cue before it. A carve-out that names only one party (R24, "by CPDC") no longer counts unless that party is the reviewer. `operation of law` is no longer a successor word.
- **IP:** `know-how`, `base` and `independently developed` count as background IP, and a reservation in one span of the clause drops IP-H2 to IP-M1 in the other spans (R36).
- **CAP-L2 (new):** a mutual exclusion of consequential damages with no cap is Low (R02, R05). One existing test in `test_risk_rules.py` asserted the old Medium default and was updated.
- **COC-L3:** catches long "shall be considered an assignment" sentences (R15).

Not changed yet: Exclusivity scope (cause 1), R32 (silent on background IP) and R01 (one-sided cap), because these are judgment calls for the advisor. R16 (free assignment tagged as Change of Control) is also still Medium.

Caveat: the fixes were chosen from the disagreements in this same 36-clause set, so the fixed numbers are optimistic until the advisor labels are in. The ASG change was checked on train clauses, not tuned on these rows. On train it moved 38 clauses off ASG-L1. In a read of a sample, most were boilerplate or one-party carve-outs.

## What this hands to 11A (Risk Validation)

- Use `review_set.csv` with advisor labels as the ground truth. `advisor_review.py compare` already computes Spearman and bucket agreement. Threshold sensitivity can reuse `risk_buckets.ALTERNATIVES`.
- Fix causes 1–3 first. Re-scoring the same 36 rows shows whether a fix helps, and because the rows are frozen it can't be tuned by resampling.
- 36 clauses is small (6 per category). One flipped label moves a category by 17 points, so read per-category numbers as direction, not precision.
