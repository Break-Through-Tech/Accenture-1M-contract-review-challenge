"""Risk buckets: Low / Medium / High thresholds and their effect (issue 10A).

Risk Rules v1 (`risk_rules.py`, #31) maps each clause straight to a level. The
numbers that decide where Low ends and High begins live in `RuleConfig`:

    min_safe_notice_days          60   termination notice below this is short
    min_safe_cap_months           12   liability cap below this many months of fees is low
    max_short_exclusivity_months  12   exclusivity this long or shorter counts as short
    broad_carve_out_count          3   this many cap exceptions counts as broad

This script fixes those values as the bucket thresholds and shows, on the
gold spans of the train split, how many clauses each one decides and how many
would move if it were set differently. The rationale for each value is in
RISK_BUCKETS.md. The val split is reported but not used to pick values, and the
test split is never read.

    python scripts/risk_buckets.py
"""
from __future__ import annotations

import argparse
import json
from dataclasses import asdict, replace
from pathlib import Path

import pandas as pd

from risk_rules import DEFAULT_CONFIG, LEVEL_SCORE, RULES, RuleConfig, score_clause

PROJECT_DIR = Path(__file__).resolve().parents[1]
PROCESSED_DIR = PROJECT_DIR / "data" / "processed"
OUTPUT_DIR = PROJECT_DIR / "results" / "risk_buckets"

LEVELS = ["Low", "Medium", "High"]

# Chosen thresholds. They equal Risk Rules v1's defaults; restated here so a
# change to either file shows up in tests/test_risk_buckets.py.
BUCKET_CONFIG = RuleConfig(
    min_safe_notice_days=60,
    min_safe_cap_months=12,
    max_short_exclusivity_months=12,
    broad_carve_out_count=3,
)

# Alternatives scored for the rationale. Each line varies one threshold.
ALTERNATIVES = {
    "min_safe_notice_days": [30, 45, 60, 90],
    "min_safe_cap_months": [6, 12, 24],
    "max_short_exclusivity_months": [6, 12, 24],
    "broad_carve_out_count": [2, 3, 4],
}
# The category each threshold acts on.
THRESHOLD_CATEGORY = {
    "min_safe_notice_days": "Termination for Convenience",
    "min_safe_cap_months": "Cap on Liability",
    "max_short_exclusivity_months": "Exclusivity",
    "broad_carve_out_count": "Cap on Liability",
}


def load_spans(split: str, processed_dir: Path = PROCESSED_DIR) -> pd.DataFrame:
    """One row per contract and rule category, with the list of gold spans."""
    splits = pd.read_csv(processed_dir / "splits.csv")
    keep = set(splits.loc[splits["split"] == split, "contract_id"])
    rows = []
    with (processed_dir / "annotations.jsonl").open(encoding="utf-8") as file:
        for line in file:
            row = json.loads(line)
            if row["contract_id"] in keep and row["category"] in RULES and row["has_annotation"]:
                spans = sorted(row["annotations"], key=lambda a: a["start"])
                rows.append({"contract_id": row["contract_id"], "category": row["category"],
                             "spans": [a["text"] for a in spans]})
    return pd.DataFrame(rows)


def score_spans(frame: pd.DataFrame, config: RuleConfig = BUCKET_CONFIG) -> pd.DataFrame:
    results = [score_clause(c, s, config=config) for c, s in zip(frame["category"], frame["spans"])]
    out = frame[["contract_id", "category"]].copy()
    out["level"] = [r.level for r in results]
    out["rule_id"] = [r.rule_id for r in results]
    out["is_default"] = [r.is_default for r in results]
    out["rationale"] = [r.rationale for r in results]
    return out


def distribution(scored: pd.DataFrame) -> pd.DataFrame:
    table = (scored.groupby(["category", "level"]).size().unstack(fill_value=0)
             .reindex(columns=LEVELS, fill_value=0))
    table["n"] = table[LEVELS].sum(axis=1)
    for level in LEVELS:
        table[f"{level} %"] = (100 * table[level] / table["n"]).round(1)
    table["unreadable (default Medium)"] = scored.groupby("category")["is_default"].sum()
    return table.reindex(list(RULES))


def sensitivity(frame: pd.DataFrame, base: pd.DataFrame) -> pd.DataFrame:
    """For each alternative threshold value, how the affected category's buckets change."""
    rows = []
    for name, values in ALTERNATIVES.items():
        category = THRESHOLD_CATEGORY[name]
        subset = frame[frame["category"] == category]
        base_levels = base.loc[subset.index, "level"]
        for value in values:
            levels = score_spans(subset, replace(BUCKET_CONFIG, **{name: value}))["level"]
            counts = levels.value_counts()
            rows.append({
                "threshold": name,
                "value": value,
                "chosen": value == getattr(BUCKET_CONFIG, name),
                "category": category,
                **{level: int(counts.get(level, 0)) for level in LEVELS},
                "clauses_moved": int((levels.values != base_levels.values).sum()),
            })
    return pd.DataFrame(rows)


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    parser.add_argument("--output-dir", type=Path, default=OUTPUT_DIR)
    args = parser.parse_args()
    args.output_dir.mkdir(parents=True, exist_ok=True)

    train = load_spans("train")
    train_scored = score_spans(train)
    val_scored = score_spans(load_spans("val"))

    for split, scored in [("train", train_scored), ("val", val_scored)]:
        table = distribution(scored)
        table.to_csv(args.output_dir / f"{split}_bucket_distribution.csv")
        print(f"\n{split}\n{table.to_string()}")

    sens = sensitivity(train, train_scored)
    sens.to_csv(args.output_dir / "threshold_alternatives_train.csv", index=False)
    print(f"\n{sens.to_string(index=False)}")

    with (args.output_dir / "config.json").open("w", encoding="utf-8") as file:
        json.dump({"bucket_config": asdict(BUCKET_CONFIG), "level_score": LEVEL_SCORE,
                   "same_as_risk_rules_default": BUCKET_CONFIG == DEFAULT_CONFIG}, file, indent=2)


if __name__ == "__main__":
    main()
