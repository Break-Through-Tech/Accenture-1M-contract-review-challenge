# Contract Triage: sample report

Validation contracts with at least one detected rule category: **72**. Input is the human-annotated spans scored by Risk Rules (no classifier errors), so this shows the roll-up logic, not end-to-end accuracy.

## How the contract score and priority work

- Level points: High 3, Medium 2, Low 1, not detected 0, times a clause weight (our judgment of cost if missed, not an Accenture rule):
  tier 1 = 3 (Cap on Liability, IP Ownership Assignment, Change of Control), tier 2 = 2 (Termination for Convenience, Exclusivity), tier 3 = 1 (Anti-Assignment).
- Score = points / maximum, as 0-100.
- **Critical**: High clauses in two or more tier-1 categories. **High**: any other High clause, including a single tier-1 High. **Needs human read**: no High found but fewer than 3 of 6 categories detected (a placeholder cut-off). **Medium**: no High, at least one Medium. **Low**: every detected clause is Low.
- The score orders contracts inside a priority; ties break on the number of High clauses.
- A category that was not detected adds 0, never a Low point, so missing is not read as safe.

## Priority distribution

| Priority | Contracts |
|---|---|
| Critical | 4 |
| High | 48 |
| Needs human read | 15 |
| Medium | 5 |
| Low | 0 |

## Review first: top 10

| Rank | Contract | Priority | Score | High | Medium | Low | Not detected | Drivers |
|---|---|---|---|---|---|---|---|---|
| 1 | DigitalCinemaDestinationsCorp_20111220_S-1_EX-10.... | Critical | 79 | 4 | 1 | 0 | 1 | Change of Control (High); IP Ownership Assignment (High); Exclusivity (High) |
| 2 | PhasebioPharmaceuticalsInc_20200330_10-K_EX-10.21... | Critical | 79 | 4 | 1 | 0 | 1 | Change of Control (High); IP Ownership Assignment (High); Exclusivity (High) |
| 3 | HEALTHGATEDATACORP_11_24_1999-EX-10.1-HOSTING AND... | Critical | 76 | 3 | 2 | 0 | 1 | Change of Control (High); IP Ownership Assignment (High); Exclusivity (High) |
| 4 | DYNAMEXINC_06_06_1996-EX-10.4-TRANSPORTATION SERV... | Critical | 67 | 3 | 1 | 1 | 1 | Change of Control (High); Cap on Liability (High); Exclusivity (High) |
| 5 | MorganStanleyDirectLendingFund_20191119_10-12GA_E... | High | 71 | 3 | 2 | 0 | 1 | Change of Control (High); Termination for Convenience (High); IP Ownership Assignment (Medium) |
| 6 | FOUNDATIONMEDICINE,INC_02_02_2015-EX-10.2-Collabo... | High | 67 | 3 | 1 | 1 | 1 | IP Ownership Assignment (High); Exclusivity (High); Termination for Convenience (High) |
| 7 | Array BioPharma Inc. - LICENSE, DEVELOPMENT AND C... | High | 62 | 2 | 2 | 1 | 1 | IP Ownership Assignment (High); Exclusivity (High); Cap on Liability (Medium) |
| 8 | ArtaraTherapeuticsInc_20200110_8-K_EX-10.5_119433... | High | 62 | 2 | 3 | 0 | 1 | Exclusivity (High); Termination for Convenience (High); IP Ownership Assignment (Medium) |
| 9 | Microgenics Corporation - Collaborative Developme... | High | 62 | 2 | 2 | 1 | 1 | IP Ownership Assignment (High); Exclusivity (High); Cap on Liability (Medium) |
| 10 | MANUFACTURERSSERVICESLTD_06_05_2000-EX-10.14-OUTS... | High | 57 | 1 | 3 | 1 | 1 | Cap on Liability (High); IP Ownership Assignment (Medium); Termination for Convenience (Medium) |

## Limits

- Rule levels over-flag (15 of 16 disagreements with the reviewer were rules rating riskier), so Critical and High are triage signals, not verdicts.
- Weights and the detection cut-off are team judgment; confirm with the advisor when possible.
- Uses annotated spans; wiring in the classifier's detections is the end-to-end pipeline task.
