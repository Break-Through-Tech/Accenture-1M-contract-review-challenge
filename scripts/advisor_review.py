"""Advisor review set and model-vs-reviewer comparison (issue 10B).

Two steps:

    python scripts/advisor_review.py build     # writes the review sheet (run once)
    python scripts/advisor_review.py compare   # compares rule buckets with reviewer buckets

`build` samples up to six detected clauses per risk category from the val
split (two per rule level where available, fixed seed) and writes
results/advisor_review/review_set.csv. That file is the validation dataset: it
is committed and not regenerated, so later rule changes are scored on the same
clauses. (The committed set was drawn on Nov 29 with a provisional scorer,
before Risk Rules v1 was merged; its rows and ids are frozen.)

The sheet has two reviewer columns:

* `draft_bucket` / `draft_note`: a first pass by the team, labelled from the
  RISK_DESIGN.md table without looking at the rule score.
* `advisor_bucket` / `advisor_note`: left blank for the challenge advisor.

`compare` re-scores every clause with the current rules, uses `advisor_bucket`
where it is filled in and `draft_bucket` otherwise, and writes agreement,
Spearman correlation, a confusion table and the list of disagreements.
"""
from __future__ import annotations

import argparse
import json
from pathlib import Path

import pandas as pd
from scipy.stats import spearmanr

from risk_buckets import load_spans
from risk_rules import RULES, score_clause

PROJECT_DIR = Path(__file__).resolve().parents[1]
OUTPUT_DIR = PROJECT_DIR / "results" / "advisor_review"
REVIEW_SET = OUTPUT_DIR / "review_set.csv"
DRAFT_LABELS = OUTPUT_DIR / "draft_labels.csv"

PER_CATEGORY = 6
PER_BUCKET = 2
SEED = 7
BUCKET_ORDER = {"Low": 1, "Medium": 2, "High": 3}


def build(split: str = "val") -> pd.DataFrame:
    scored = load_spans(split)
    scored["level"] = [score_clause(c, s).level for c, s in zip(scored["category"], scored["spans"])]
    picks = []
    for category in RULES:
        pool = scored[scored["category"] == category]
        chosen = pd.concat([
            pool[pool["level"] == b].sample(
                min(PER_BUCKET, int((pool["level"] == b).sum())), random_state=SEED)
            for b in ["High", "Medium", "Low"]
        ])
        if len(chosen) < PER_CATEGORY:
            rest = pool.drop(chosen.index)
            chosen = pd.concat([chosen, rest.sample(
                min(PER_CATEGORY - len(chosen), len(rest)), random_state=SEED)])
        picks.append(chosen)
    review = pd.concat(picks).reset_index(drop=True)
    review.insert(0, "review_id", [f"R{i + 1:02d}" for i in range(len(review))])
    review["spans_json"] = [json.dumps(s, ensure_ascii=False) for s in review.pop("spans")]
    review["evidence"] = [" ... ".join(json.loads(s)) for s in review["spans_json"]]
    review["n_spans"] = [len(json.loads(s)) for s in review["spans_json"]]
    review = review.drop(columns=["level"])
    review["split"] = split
    review["advisor_bucket"] = ""
    review["advisor_note"] = ""
    return review


def attach_drafts(review: pd.DataFrame) -> pd.DataFrame:
    if not DRAFT_LABELS.exists():
        review["draft_bucket"] = ""
        review["draft_note"] = ""
        return review
    drafts = pd.read_csv(DRAFT_LABELS, dtype=str).fillna("")
    review = review.drop(columns=["draft_bucket", "draft_note"], errors="ignore")
    return review.merge(drafts, on="review_id", how="left", validate="1:1")


def reviewer_labels(review: pd.DataFrame) -> pd.DataFrame:
    review = review.copy()
    advisor = review["advisor_bucket"].fillna("").str.strip().str.title()
    draft = review["draft_bucket"].fillna("").str.strip().str.title()
    review["reviewer_bucket"] = advisor.where(advisor != "", draft)
    review["reviewer_source"] = ["advisor" if a else ("team draft" if d else "")
                                 for a, d in zip(advisor, draft)]
    bad = set(review["reviewer_bucket"]) - set(BUCKET_ORDER) - {""}
    if bad:
        raise ValueError(f"Reviewer buckets must be Low, Medium or High, got {sorted(bad)}")
    return review


def compare(review: pd.DataFrame) -> dict:
    results = [score_clause(c, json.loads(s))
               for c, s in zip(review["category"], review["spans_json"])]
    review = reviewer_labels(review)
    review["rule_bucket"] = [r.level for r in results]
    review["rule_id"] = [r.rule_id for r in results]
    review["rule_rationale"] = [r.rationale for r in results]
    labelled = review[review["reviewer_bucket"] != ""].copy()
    labelled["agree"] = labelled["rule_bucket"] == labelled["reviewer_bucket"]
    labelled["gap"] = (labelled["rule_bucket"].map(BUCKET_ORDER)
                       - labelled["reviewer_bucket"].map(BUCKET_ORDER))

    rho, p_value = spearmanr(labelled["rule_bucket"].map(BUCKET_ORDER),
                             labelled["reviewer_bucket"].map(BUCKET_ORDER))
    per_category = labelled.groupby("category").agg(
        n=("agree", "size"), agree=("agree", "sum"),
        over=("gap", lambda g: int((g > 0).sum())), under=("gap", lambda g: int((g < 0).sum())))
    per_category["agreement %"] = (100 * per_category["agree"] / per_category["n"]).round(1)
    per_category = per_category.reindex(list(RULES))
    confusion = pd.crosstab(labelled["rule_bucket"], labelled["reviewer_bucket"],
                            rownames=["rule"], colnames=["reviewer"]).reindex(
        index=list(BUCKET_ORDER), columns=list(BUCKET_ORDER), fill_value=0)

    return {
        "review": review,
        "labelled": labelled,
        "summary": {
            "n_reviewed": int(len(labelled)),
            "sources": labelled["reviewer_source"].value_counts().to_dict(),
            "bucket_agreement": round(float(labelled["agree"].mean()), 3),
            "off_by_two_buckets": int((labelled["gap"].abs() == 2).sum()),
            "rule_higher_than_reviewer": int((labelled["gap"] > 0).sum()),
            "rule_lower_than_reviewer": int((labelled["gap"] < 0).sum()),
            "spearman_rho": round(float(rho), 3),
            "spearman_p": round(float(p_value), 4),
            "rule_defaults_in_reviewed": int(labelled["rule_id"].str.endswith(".default").sum()),
        },
        "per_category": per_category,
        "confusion": confusion,
    }


def write_outputs(result: dict, output_dir: Path) -> None:
    output_dir.mkdir(parents=True, exist_ok=True)
    labelled = result["labelled"]
    with (output_dir / "comparison_summary.json").open("w", encoding="utf-8") as file:
        json.dump(result["summary"], file, indent=2)
    result["per_category"].to_csv(output_dir / "agreement_by_category.csv")
    result["confusion"].to_csv(output_dir / "confusion.csv")
    columns = ["review_id", "category", "contract_id", "rule_bucket", "reviewer_bucket",
               "reviewer_source", "rule_id", "rule_rationale", "draft_note", "advisor_note"]
    labelled.loc[~labelled["agree"], columns].to_csv(output_dir / "disagreements.csv", index=False)
    result["review"].drop(columns=["evidence", "spans_json"]).to_csv(output_dir / "comparison.csv", index=False)


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    parser.add_argument("step", choices=["build", "compare"])
    parser.add_argument("--review-set", type=Path, default=REVIEW_SET)
    parser.add_argument("--force", action="store_true", help="overwrite an existing review set")
    args = parser.parse_args()

    if args.step == "build":
        if args.review_set.exists() and not args.force:
            raise SystemExit(f"{args.review_set} exists; it is the fixed validation set. "
                             "Use --force to rebuild it.")
        review = attach_drafts(build())
        args.review_set.parent.mkdir(parents=True, exist_ok=True)
        review.to_csv(args.review_set, index=False)
        print(f"wrote {len(review)} clauses to {args.review_set}")
        return

    review = pd.read_csv(args.review_set, dtype={"advisor_bucket": str, "draft_bucket": str})
    review = attach_drafts(review)
    result = compare(review)
    write_outputs(result, args.review_set.parent)
    print(json.dumps(result["summary"], indent=2))
    print(result["per_category"].to_string())
    print(result["confusion"].to_string())


if __name__ == "__main__":
    main()
