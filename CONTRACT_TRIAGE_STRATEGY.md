# Contract Triage Strategy

Issue #35. Builds on the risk rules (`scripts/risk_rules.py`) and the buckets in [RISK_BUCKETS.md](RISK_BUCKETS.md). Code: `scripts/contract_triage.py`. Sample report: [results/contract_triage/TRIAGE_REPORT.md](results/contract_triage/TRIAGE_REPORT.md).

The weights and cut-offs below are **team judgment, not Accenture rules**. They are starting values to confirm with the advisor.

## The priority scale

| Priority | When | Review |
|---|---|---|
| Critical | High clauses in two or more tier-1 categories | First |
| High | Any other High clause, including a single tier-1 High | Next |
| Needs human read | No High found, but fewer than 3 of 6 categories detected | Before Medium: "not found" may be a classifier miss |
| Medium | No High, at least one Medium | After |
| Low | Every detected clause is Low | Skim |

Tier-1 categories (weight 3): Cap on Liability, IP Ownership Assignment, Change of Control. Tier 2 (weight 2): Termination for Convenience, Exclusivity. Tier 3 (weight 1): Anti-Assignment. The contract score (0-100) is the weighted sum of level points (High 3, Medium 2, Low 1, not detected 0) and orders contracts inside a priority.

## Scenarios

| Scenario | Strategy | Status |
|---|---|---|
| Many contracts to review | Rank by priority, then score; work top-down | Built |
| Classifier may have missed clauses | "Needs human read" band; not detected scores 0, never Low | Built (cut-off of 3 is a placeholder) |
| Rules over-flag (15 of 16 reviewer disagreements) | Treat Critical/High as triage signals, not verdicts; show the rule and rationale | Built (rationale per clause) |
| Reviewer sits on a different side of the deal | Switch the rule set by party (customer-side outputs exist) | Partly built |
| Limited reviewer hours | Output the top N contracts and which clauses to read first | Next |
| Reviewers disagree with a rating | Collect corrections and tune thresholds | Next |

## Open decisions

- Confirm tier weights with the advisor.
- Tune the "needs human read" cut-off once the classifier's detections feed the roll-up (currently annotated spans are used).
- Critical needs two tier-1 High clauses (`MIN_CRITICAL`); one tier-1 High left 31 of 72 validation contracts Critical.
