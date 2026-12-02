### Agreement with labels (95% bootstrap interval)

| set | rules | n | agreement_95 | spearman_95 | weighted_kappa | rule_higher | rule_lower | off_by_two |
|---|---|---|---|---|---|---|---|---|
| original | v1 | 36 | 0.56 (0.39–0.72) | 0.66 (0.45–0.81) | 0.552 | 15 | 1 | 1 |
| original | current | 36 | 0.69 (0.53–0.83) | 0.73 (0.53–0.88) | 0.675 | 11 | 0 | 1 |
| holdout | v1 | 36 | 0.53 (0.36–0.69) | 0.32 (-0.03–0.63) | 0.326 | 12 | 5 | 4 |
| holdout | current | 36 | 0.56 (0.39–0.72) | 0.37 (0.03–0.67) | 0.398 | 10 | 6 | 4 |

### Agreement by category (clauses agreeing / labelled)

| category | original v1 | original current | holdout v1 | holdout current |
|---|---|---|---|---|
| Cap on Liability | 3/6 | 5/6 | 2/6 | 4/6 |
| Termination for Convenience | 6/6 | 6/6 | 5/6 | 5/6 |
| Change of Control | 4/6 | 5/6 | 3/6 | 3/6 |
| Anti-Assignment | 5/6 | 6/6 | 6/6 | 5/6 |
| Exclusivity | 1/6 | 1/6 | 3/6 | 3/6 |
| IP Ownership Assignment | 1/6 | 2/6 | 0/6 | 0/6 |

### Notice-day sensitivity (Termination for Convenience)

| rules | notice_days | chosen | val_clauses | val_Low | val_Medium | val_High | val_moved_vs_chosen | original_tfc_agree | original_tfc_n | original_agreement | holdout_tfc_agree | holdout_tfc_n | holdout_agreement |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| v1 | 30 | False | 34 | 11 | 15 | 8 | 4 | 5 | 6 | 0.528 | 3 | 6 | 0.472 |
| v1 | 45 | False | 34 | 9 | 15 | 10 | 0 | 6 | 6 | 0.556 | 5 | 6 | 0.528 |
| v1 | 60 | True | 34 | 9 | 15 | 10 | 0 | 6 | 6 | 0.556 | 5 | 6 | 0.528 |
| v1 | 90 | False | 34 | 8 | 13 | 13 | 4 | 6 | 6 | 0.556 | 5 | 6 | 0.528 |
| current | 30 | False | 34 | 11 | 15 | 8 | 4 | 5 | 6 | 0.667 | 3 | 6 | 0.500 |
| current | 45 | False | 34 | 9 | 15 | 10 | 0 | 6 | 6 | 0.694 | 5 | 6 | 0.556 |
| current | 60 | True | 34 | 9 | 15 | 10 | 0 | 6 | 6 | 0.694 | 5 | 6 | 0.556 |
| current | 90 | False | 34 | 8 | 13 | 13 | 4 | 6 | 6 | 0.694 | 5 | 6 | 0.556 |
