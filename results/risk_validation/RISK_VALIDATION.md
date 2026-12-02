# Risk Validation: rule buckets vs human labels, and notice-day sensitivity

Issue #34. Checks the risk rules against human Low/Medium/High labels (Spearman correlation and bucket agreement) and tests how sensitive the buckets are to the 60-day notice threshold, the one threshold that changes labels ([RISK_BUCKETS.md](../../RISK_BUCKETS.md)).

Reproduce with `python scripts/risk_validation.py validate`. The test split is never read.

## Short version

- **The #46 rule fixes did not generalize.** On the 36 clauses they were written from, agreement rose from 56% to 69%. On 36 new clauses, it rose only from 53% to 56%, which is well inside the noise.
- **On new clauses, the rules agree with the labels about half the time** (56%, Spearman 0.37). The rankings are only weakly related.
- **IP Ownership Assignment is the weakest category: 0/6 on new clauses** with both rule versions. Exclusivity is still 3/6 or worse, because its "locked in" rule fires on narrow deals.
- **The 60-day notice threshold holds up.** Moving it anywhere from 45 to 60 changes no validation clause. Dropping it to 30 lowers agreement on both labelled sets. Moving it to 90 changes 4 of 34 clauses but no labelled result, so 60 vs 90 cannot be decided from these labels.

## Method

### Two labelled sets

| Set | Clauses | Labels | Used to write the #46 fixes? |
|---|---|---|---|
| **Original** (`results/advisor_review/review_set.csv`) | 36 val clauses, 6 per category | Team draft (#33) | **Yes** |
| **Held-out** (`holdout_set.csv`) | 36 *different* val clauses, 6 per category | See below | No |

The held-out set was drawn by `risk_validation.py sample` in the same way as the original: up to two clauses per rule level per category, with a fixed seed, skipping every contract and category already in the original set. The sheet contains only the clause text, shuffled within each category, so the labeller never saw a rule bucket. The rules were not run on these clauses until all 36 labels were final.

**Who labelled the held-out set.** Parth agreed the team could set the reference labels itself. The issue assignee labelled the 6 Termination for Convenience clauses and 1 Change of Control clause against [RISK_DESIGN.md](../../RISK_DESIGN.md). A rubric-consistency check (reading each clause against the table, without rule output) corrected 1 of them. The remaining 29 were **drafted by an AI assistant (Claude) and reviewed by the assignee, who accepted all 29 unchanged.** Notes starting `AI draft` mark those rows, and 16 of them are flagged `judgment`, meaning the rubric could reasonably support another bucket.

Two consequences:
- **v1 vs current on the same set is a fair comparison:** both are scored against identical labels.
- **Original vs held-out levels are not directly comparable,** because the labellers differ (team draft vs AI draft reviewed by the assignee). Part of the drop may come from different readings, not from the rules. Also, a Claude session helped review the #46 rules, so the held-out labels are not fully independent of the people and tools that shaped those rules.

### Conventions (same as the team draft)

Risk is judged from the reviewing party's side. A one-sided term counts as against the reviewer unless it is harmless either way. When a category has several passages, the highest level wins.

### Metrics

Exact bucket agreement, Spearman correlation and quadratic-weighted Cohen's kappa, which gives partial credit for being one bucket off. All have 95% bootstrap intervals (2,000 resamples of the clauses), because 36 clauses is small: one flipped label moves a category by 17 points. Both rule versions are scored: **v1** (`scripts/risk_rules_v1.py`, a frozen copy of the rules before #46) and **current** (`scripts/risk_rules.py`).

## Results

### Agreement with labels

| Set | Rules | Agreement (95% interval) | Spearman (95% interval) | Weighted kappa | Rules higher / lower | Off by two |
|---|---|---|---|---|---|---|
| Original | v1 | 0.56 (0.39–0.72) | 0.66 (0.45–0.81) | 0.55 | 15 / 1 | 1 |
| Original | current | 0.69 (0.53–0.83) | 0.73 (0.53–0.88) | 0.68 | 11 / 0 | 1 |
| Held-out | v1 | 0.53 (0.36–0.69) | 0.32 (−0.03–0.63) | 0.33 | 12 / 5 | 4 |
| Held-out | current | 0.56 (0.39–0.72) | 0.37 (0.03–0.67) | 0.40 | 10 / 6 | 4 |

The 13-point gain on the original set shrinks to 3 points on new clauses, and every interval overlaps. On the held-out set, the rules also under-flag as often as they over-flag (10 higher, 6 lower), unlike the clear upward bias on the original set. The 16 judgment rows are harder: the current rules agree on 44% of them, against 65% of the 20 clear-cut rows.

### By category (clauses agreeing / 6)

| Category | Original v1 | Original current | Held-out v1 | Held-out current |
|---|---|---|---|---|
| Cap on Liability | 3 | 5 | 2 | 4 |
| Termination for Convenience | 6 | 6 | 5 | 5 |
| Change of Control | 4 | 5 | 3 | 3 |
| Anti-Assignment | 5 | 6 | 6 | 5 |
| Exclusivity | 1 | 1 | 3 | 3 |
| IP Ownership Assignment | 1 | 2 | 0 | 0 |

The Cap on Liability fix (a plain mutual damages exclusion now scores Low) is the one that carried over to new clauses. Anti-Assignment lost a clause on the held-out set because of a #46 change (H19, below).

### Where the current rules disagree with the held-out labels

From `disagreements_current.csv`, grouped by cause:

1. **IP Ownership: the rules invert the scale (0/6).** IP-H2 ("owns all, no reservation") fires on a narrow two-way swap of trademarks and regulatory filings (H31), a mutual defensive assignment (H35), and a clause that keeps "FMI Improvements" for the vendor (H33). Meanwhile, the two broadest assignments, "all rights in any Intellectual Property" (H32) and "all ... rights for hardware, software, design and documentation" (H34), fall to IP-M2 "scope unclear". → Treat "all rights in any/all ..." as broad; recognise "except for [X] Improvements" as a reservation; treat mutual or narrow transfers as not High.
2. **Exclusivity: "locked in" fires on narrow deals (H25, H27, H29).** One product category at one venue, a sponsorship with a refund exit, and an exclusive right with carve-outs all score High. This is cause 1 from the advisor review, still open. → The narrow-scope and exit checks proposed there.
3. **Change of Control: a termination right read as "notice only" (H13, label High, rule Low).** The servicer can terminate on a change of control of ISO with 180 days' notice. COC-L1 sees "notice" and scores Low. **This is the most serious miss: a High clause scored Low.** → Check for a termination or consent verb before COC-L1 applies. H16 (the other party can terminate on a sale or merger, written as a list) was unreadable and defaulted to Medium.
4. **Anti-Assignment: regression from #46 (H19, label Medium; v1 Medium, current Low).** The new ASG-L1 treats an affiliates-only exception as free transfer, but there is no merger-successor carve-out. → Require a successor or merger carve-out, not just affiliates, for Low.
5. **Cap on Liability: a cap stated in years of revenue is missed (H04, label Low, rule Medium).** "Net revenue received ... during the five (5) year period" is a mutual cap far above 12 months, but CAP-M5 reads it as no monetary cap. H06 (mutual 3% cap plus an IBM-only $25,000 cap) is a judgment row; the rules say High.
6. **Termination for Convenience: H10** is a judgment row (redacted notice, likely payment obligation, scope of work only). The rules say Medium and the label says High.

## Notice-day sensitivity

Termination for Convenience re-scored with the notice threshold at 30, 45, 60 and 90 days. "Moved" counts the 34 val clauses that change bucket compared with 60 days, which needs no labels. The agreement columns re-score only the Termination clauses and leave the other categories as they are.

| Notice days | Val clauses moved (of 34) | Low / Medium / High | Original agreement | Held-out agreement | Termination agree, original / held-out |
|---|---|---|---|---|---|
| 30 | 4 | 11 / 15 / 8 | 0.667 | 0.500 | 5/6, 3/6 |
| 45 | 0 | 9 / 15 / 10 | 0.694 | 0.556 | 6/6, 5/6 |
| **60** (chosen) | 0 | 9 / 15 / 10 | 0.694 | 0.556 | 6/6, 5/6 |
| 90 | 4 | 8 / 13 / 13 | 0.694 | 0.556 | 6/6, 5/6 |

(Current rules. v1 gives the same pattern, because #46 did not touch Termination for Convenience.)

- **45 to 60 is a plateau:** no validation clause has a notice period in that range, so any value there gives identical buckets.
- **30 is worse:** it moves 4 clauses and costs one Termination agreement on the original set and two on the held-out set.
- **90 moves 4 clauses but changes no labelled result,** because none of the 12 labelled Termination clauses has a notice period between 60 and 90 days. These labels cannot separate 60 from 90.
- **Recommendation: keep 60.** It matches the design table, sits on a stable plateau, and beats 30. Revisit 90 only if the team wants 60–89 days of notice to count as short, and label clauses in that range to test it.

## Recommendations

1. **Fix IP Ownership first.** It scores 0/6 on new clauses, and two of the misses under-call broad assignments.
2. **Fix the Change of Control "notice only" misread (H13).** It turns a High clause into Low, which is the costly direction for a triage tool.
3. **Revert or tighten #46's Anti-Assignment change (H19):** affiliates-only should not count as free transfer.
4. **Add the Exclusivity narrow-scope and exit checks** from the advisor review.
5. **Score every future rule change on the held-out set,** not only on the original 36. The original set is now effectively training data for the rules.
6. **For a stronger final number,** have a second team member label the held-out set independently and report human-vs-human agreement next to rules-vs-human. That shows how much of the 56% is rule error and how much is genuine ambiguity: 16 of 36 clauses were judgment calls.

## Files

| File | Contents |
|---|---|
| `holdout_set.csv` | The 36 held-out clauses and their labels (`label_bucket`, `label_note`) |
| `clauses.csv` | Every labelled clause in both sets with v1 and current buckets, rule ids and the current rationale |
| `agreement.csv`, `agreement_by_category.csv`, `confusion.csv` | Metrics behind the tables above |
| `disagreements_current.csv` | Clauses where the current rules disagree with the label |
| `notice_sensitivity.csv` | The notice-day sweep, both rule versions |
| `tables.md` | All tables as generated |
| `config.json` | Settings (bootstrap, seeds, thresholds, label sources) |
