# Risk Buckets: Low / Medium / High thresholds

Task 10A. Builds on the risk-factor table in [RISK_DESIGN.md](RISK_DESIGN.md) (#30) and the rule engine in `scripts/risk_rules.py` (Risk Rules v1, #31).

## How a clause gets its bucket

Risk Rules v1 reads facts out of a detected clause (who holds the right, days of notice, months of fees, number of carve-outs) and maps them straight to a level. There is no hidden score: the bucket is the level of the rule that fired, and every result carries its rule id and a one-sentence rationale.

| Bucket | Meaning | Score used for roll-ups |
|---|---|---|
| High | Matches the High column of the design table | 3 |
| Medium | Matches the Medium column, **or** the clause was detected but no rule could read it (rule id ends in `.default`) | 2 |
| Low | Positive evidence that it matches the Low column | 1 |
| Unknown | Category not detected in the contract | 0 |

Two choices behind this:
- **Low needs evidence.** An unreadable clause goes to Medium, not Low, so a clause the rules don't understand still gets looked at.
- **Unknown is not Low.** The classifier misses some clauses (baseline recall for Change of Control is 0.24), so "not found" can't mean "safe".

When a category appears more than once in a contract, the highest level wins.

## The thresholds

The cut points live in `RuleConfig`. `scripts/risk_buckets.py` fixes them as `BUCKET_CONFIG` and `tests/test_risk_buckets.py` pins them, so changing one breaks a test on purpose.

| Threshold | Value | Category | Rationale |
|---|---|---|---|
| `min_safe_notice_days` | 60 | Termination for Convenience | 60 days is about one billing cycle plus time to find a replacement vendor. Under that, the contract's value can disappear before we can react. It is also the number written into the design table. |
| `min_safe_cap_months` | 12 | Cap on Liability | 12 months of fees is the common market default for a mutual cap. Below that, one bad incident can cost more than the contract is worth. |
| `max_short_exclusivity_months` | 12 | Exclusivity | One year or less is short enough to wait out. Past 12 months with no minimums or exit, the table calls it "locked in", so the step is **Low to High** with no Medium in between. |
| `broad_carve_out_count` | 3 | Cap on Liability | One or two carve-outs (confidentiality, indemnity) are standard. Three or more usually means the cap has stopped protecting much. |

### What each threshold actually changes (train split, gold spans)

`python scripts/risk_buckets.py` re-scores the train clauses with each threshold moved one step either way. Output: `results/risk_buckets/threshold_alternatives_train.csv`.

| Threshold | Value tried | Low | Medium | High | Clauses that move |
|---|---|---|---|---|---|
| notice days | 30 | 36 | 57 | 26 | 20 |
| notice days | 45 | 26 | 58 | 35 | 1 |
| **notice days** | **60** | **25** | **59** | **35** | **0** |
| notice days | 90 | 21 | 52 | 46 | 15 |
| cap months | 6 / 12 / 24 | 0–1 | 142–143 | 39 | 0–1 |
| exclusivity months | 6 / 12 / 24 | 1 | 12 | 104 | 0 |
| carve-out count | 2 / 3 / 4 | 1 | 142 | 39 | 0 |

What this shows:
- **Notice days is the only threshold that matters right now.** 60 sits in a stable spot: moving to 45 changes 1 clause, but 30 or 90 moves 15–20 (out of 119). So 60 is kept, and 11A should test 45–90 against advisor labels.
- **The other three barely change anything,** and that's not because they are well tuned. The rules rarely reach them: 70 of 182 Cap on Liability clauses are unreadable and fall to the Medium default before the months or carve-out check runs, and Exclusivity is decided by the "no minimums or exit" check. Tuning these numbers won't fix their buckets. Improving the rules that run before them will.

## Bucket distribution (gold spans)

From `results/risk_buckets/{train,val}_bucket_distribution.csv`.

| Category | Train n | Low % | Medium % | High % | Unreadable | Val n | Val High % |
|---|---|---|---|---|---|---|---|
| Cap on Liability | 182 | 0.5 | 78.0 | 21.4 | 70 | 49 | 18.4 |
| Termination for Convenience | 119 | 21.0 | 49.6 | 29.4 | 4 | 34 | 29.4 |
| Change of Control | 76 | 10.5 | 21.1 | 68.4 | 16 | 19 | 63.2 |
| Anti-Assignment | 238 | 35.3 | 59.7 | 5.0 | 38 | 64 | 9.4 |
| Exclusivity | 117 | 0.9 | 10.3 | 88.9 | 5 | 30 | 93.3 |
| IP Ownership Assignment | 80 | 0.0 | 57.5 | 42.5 | 8 | 20 | 70.0 |

Train and val look alike, so the thresholds aren't fitted to one split. The skews are the problem: Exclusivity is almost all High and Cap on Liability is almost never Low.

## Test examples

### Written to the design table (`tests/test_risk_buckets.py`)

17 clauses, at least one per bucket per category, all pass. A few:

| Category | Bucket | Clause | Rule |
|---|---|---|---|
| Termination for Convenience | Low | Either party may terminate for convenience upon ninety (90) days' prior written notice. | TFC-L1 |
| Termination for Convenience | Medium | Either party may terminate for any reason upon thirty (30) days' written notice. | TFC-M1 |
| Termination for Convenience | High | Company may terminate at any time, for any reason, upon fifteen (15) days' notice. | TFC-H1 |
| Cap on Liability | Low | Neither party's total liability shall exceed the fees paid or payable in the twelve (12) months preceding the claim. | CAP-L1 |
| Cap on Liability | Medium | Except for breaches of confidentiality, neither party's liability shall exceed the fees paid in the three (3) months preceding the claim. | CAP-M1 |
| Anti-Assignment | Medium | Neither party may assign without the other's consent, such consent not to be unreasonably withheld. | ASG-M1 |
| Anti-Assignment | High | Licensee shall not assign without Licensor's consent, which Licensor may withhold in its sole discretion. | ASG-H2 |
| Exclusivity | Low | For a period of six (6) months, Distributor shall be the exclusive distributor in the Territory. | EXC-L2 |
| IP Ownership Assignment | Medium | Contractor assigns all rights in the Deliverables but retains its pre-existing technology. | IP-M1 |

Boundary tests check one step either side of each threshold: 59 vs 60 days (mutual: Medium vs Low; one-sided: High vs Medium), 11 vs 12 months of fees, 12 vs 13 months of exclusivity. There are also tests for Unknown, highest-span-wins, and that loosening the notice threshold to 30 days moves a 45-day clause from Medium to Low.

IP Ownership "Low" (we own the work product) has no test, because it needs `reviewer_aliases` to know who "we" are.

### Real CUAD clauses (train split)

| Category | Bucket | Rule | Clause (shortened) |
|---|---|---|---|
| Termination for Convenience | Low | TFC-L1 | either Party may terminate this Agreement ... for any reason ... upon giving the other Party sixty (60) days prior written notice |
| Termination for Convenience | Medium | TFC-M2 | Rogers may terminate this Agreement, at any time, upon sixty (60) days' prior written notice |
| Termination for Convenience | High | TFC-H1 | This Agreement may be terminated by Honeywell at any time, in its sole discretion |
| Anti-Assignment | Low | ASG-L1 | no such approval shall be required for an assignment to a financially responsible affiliate |
| Anti-Assignment | Medium | ASG-M3 | neither party may assign ... without the other party's prior written approval |
| Anti-Assignment | High | ASG-H1 | FCC may not assign or delegate its rights or obligations pursuant to this Agreement |
| Cap on Liability | High | CAP-H2 | the Agent shall not be liable for any loss ... which in the aggregate exceeds the amount paid ... to the Agent |
| Change of Control | High | COC-H1 | Either party may terminate ... upon 30 days written notice if either Party's corporate structure has undergone a material ownership change |
| IP Ownership Assignment | High | IP-H2 | Licensee hereby transfers and assigns to VOTOCAST all rights, title and interest |

## Problems found while setting the thresholds

1. **ASG-L1 fires too easily (bug in `risk_rules.py`).** "Free transfer" is detected when the clause has *any* "without consent" phrase plus *any* successor word, anywhere in the text. So "binding on successors and assigns; no party may assign by operation of law or otherwise without consent" gets Low, when it should be ASG-M3 (Medium). In a random 12 of the 84 train ASG-L1 results, 4 were misreads like this. Suggested fix for Sai: require the successor or affiliate word within about 150 characters *after* an exception cue (`except`, `provided that`, `however`, `may assign ... without`), and drop `operation of law` from `_SUCCESSOR_RE`.
2. **Exclusivity leans High** (89%), as Sai flagged in #31. Minimums and exits are often written elsewhere in the contract, so the span alone looks like a lock-in.
3. **Cap on Liability is mostly unreadable** (70 of 182). Most of these spans are plain consequential-damages exclusions with no cap figure. They should probably get their own Low rule (mutual exclusion, no cap) instead of the Medium default.

**Update:** problems 1 and 3 are fixed on the `risk-rules-fixes` branch (ASG-L1 carve-out check, new CAP-L2 rule). Problem 2 (Exclusivity) is still open. The distribution CSVs in `results/risk_buckets/` are regenerated with the fixes, so they no longer match the table above. Cap on Liability unreadable drops from 70 to 17 on train.

The advisor-review comparison (10B, `results/advisor_review/ADVISOR_REVIEW.md`) finds the same three issues independently.

## Running it

```
python scripts/risk_buckets.py          # distributions + threshold alternatives -> results/risk_buckets/
python -m pytest tests/test_risk_buckets.py
```
