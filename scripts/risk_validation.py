"""Risk validation: rule buckets vs human labels, and notice-day sensitivity (issue #34).

Two steps:

    python scripts/risk_validation.py sample     # draws the held-out labelling sheet (run once)
    python scripts/risk_validation.py validate   # agreement, Spearman, sensitivity

Two labelled sets are scored:

* original: the 36 clauses in results/advisor_review/review_set.csv, labelled by the
  team draft (or the advisor, where filled in). The #46 rule fixes were written by
  reading the disagreements on these clauses, so the fixed rules' agreement here is
  optimistic.
* holdout: 36 new val clauses drawn by `sample`, none of them in the original set.
  The sheet holds only the clause text and empty `label_bucket` / `label_note`
  columns, in shuffled order, so the labeller never sees a rule bucket. Neither
  rule version was tuned on these clauses, so this is the fair before/after.

Each set is scored with Risk Rules v1 (frozen in risk_rules_v1.py) and the current
rules. Agreement and Spearman come with 95% bootstrap intervals, because 36 clauses
is small. The sensitivity part re-scores Termination for Convenience with the notice
threshold at 30, 45, 60 and 90 days: how many val clauses change bucket (no labels
needed), and how agreement with the labels moves. The test split is never read.
"""
from __future__ import annotations

import argparse
import json
import warnings
from dataclasses import replace
from itertools import product
from pathlib import Path
from types import ModuleType

import numpy as np
import pandas as pd
from sklearn.metrics import cohen_kappa_score

import risk_rules
import risk_rules_v1
from advisor_review import BUCKET_ORDER, REVIEW_SET, attach_drafts, reviewer_labels
from risk_buckets import LEVELS, load_spans

PROJECT_DIR = Path(__file__).resolve().parents[1]
OUTPUT_DIR = PROJECT_DIR / "results" / "risk_validation"
HOLDOUT_SET = OUTPUT_DIR / "holdout_set.csv"

RULE_VERSIONS: dict[str, ModuleType] = {"v1": risk_rules_v1, "current": risk_rules}
PER_CATEGORY = 6
PER_BUCKET = 2
SEED = 11  # not the advisor review's 7, so the draw is independent of it
N_BOOTSTRAP = 2000
BOOTSTRAP_SEED = 0
NOTICE_DAYS = [30, 45, 60, 90]
NOTICE_CATEGORY = "Termination for Convenience"


# --- held-out sheet ---------------------------------------------------------------

def sample(review_set: pd.DataFrame) -> pd.DataFrame:
    """Draw new val clauses, as advisor_review.build does, skipping the original set.

    Up to two clauses per current-rule level per category so every bucket shows up.
    The level is used only to pick clauses; it is not written to the sheet, and each
    category's rows are shuffled so their order does not give the level away.
    """
    used = set(zip(review_set["contract_id"], review_set["category"]))
    pool = load_spans("val")
    pool = pool[[key not in used for key in zip(pool["contract_id"], pool["category"])]]
    pool = pool.assign(level=[r.level for r in score(risk_rules, pool["category"], pool["spans"])])
    picks: list[pd.DataFrame] = []
    for category in risk_rules.RULES:
        group = pool.loc[pool["category"] == category]
        chosen = pd.concat([
            group.loc[group["level"] == level].sample(
                min(PER_BUCKET, int((group["level"] == level).sum())), random_state=SEED)
            for level in ["High", "Medium", "Low"]
        ])
        if len(chosen) < PER_CATEGORY:
            rest = group.drop(chosen.index)
            chosen = pd.concat([chosen, rest.sample(
                min(PER_CATEGORY - len(chosen), len(rest)), random_state=SEED)])
        picks.append(chosen.sample(frac=1, random_state=SEED))

    chosen = pd.concat(picks, ignore_index=True)
    spans_json = [json.dumps(s, ensure_ascii=False) for s in chosen["spans"]]
    return pd.DataFrame({
        "review_id": [f"H{i + 1:02d}" for i in range(len(chosen))],
        "contract_id": chosen["contract_id"],
        "category": chosen["category"],
        "spans_json": spans_json,
        "evidence": [" ... ".join(json.loads(s)) for s in spans_json],
        "n_spans": [len(json.loads(s)) for s in spans_json],
        "split": "val",
        "label_bucket": "",
        "label_note": "",
    })


# --- scoring ----------------------------------------------------------------------

def score(rules: ModuleType, categories, spans, config=None) -> list:
    kwargs = {} if config is None else {"config": config}
    return [rules.score_clause(c, s, **kwargs) for c, s in zip(categories, spans)]


def clean_labels(values: pd.Series) -> pd.Series:
    labels = values.fillna("").astype(str).str.strip().str.title()
    bad = set(labels) - set(BUCKET_ORDER) - {""}
    if bad:
        raise ValueError(f"Labels must be Low, Medium or High, got {sorted(bad)}")
    return labels


def load_labelled_sets(review_path: Path = REVIEW_SET,
                       holdout_path: Path = HOLDOUT_SET) -> dict[str, pd.DataFrame]:
    """Labelled clauses per set: review_id, category, spans, label (+ label source)."""
    review = reviewer_labels(attach_drafts(pd.read_csv(review_path, dtype=str)))
    sets = {"original": review.assign(label=review["reviewer_bucket"],
                                      label_source=review["reviewer_source"])}
    if holdout_path.exists():
        holdout: pd.DataFrame = pd.read_csv(holdout_path, dtype=str)
        sets["holdout"] = holdout.assign(label=clean_labels(holdout.loc[:, "label_bucket"]),
                                         label_source="holdout labeller")
    out = {}
    for name, frame in sets.items():
        frame = frame[frame["label"] != ""].reset_index(drop=True)
        if len(frame):
            out[name] = frame.assign(spans=[json.loads(s) for s in frame["spans_json"]])
    return out


# --- metrics ----------------------------------------------------------------------

def _spearman(y: np.ndarray, r: np.ndarray) -> float:
    with warnings.catch_warnings():
        warnings.simplefilter("ignore")  # constant resamples give nan, which is skipped
        return float(pd.Series(y).corr(pd.Series(r), method="spearman"))


def bootstrap_interval(y: np.ndarray, r: np.ndarray, stat) -> tuple[float, float]:
    """95% percentile interval of stat(labels, rules) over clause resamples."""
    rng = np.random.default_rng(BOOTSTRAP_SEED)
    draws = rng.integers(0, len(y), size=(N_BOOTSTRAP, len(y)))
    values = np.array([stat(y[i], r[i]) for i in draws])
    low, high = np.nanpercentile(values, [2.5, 97.5])
    return float(low), float(high)


def agreement_metrics(labels: pd.Series, levels: pd.Series) -> dict:
    y = labels.map(BUCKET_ORDER).to_numpy()
    r = levels.map(BUCKET_ORDER).to_numpy()
    gap = r - y
    agree_low, agree_high = bootstrap_interval(y, r, lambda a, b: float((a == b).mean()))
    rho_low, rho_high = bootstrap_interval(y, r, _spearman)
    return {
        "n": int(len(y)),
        "agreement": float((gap == 0).mean()),
        "agreement_low": agree_low, "agreement_high": agree_high,
        "spearman": _spearman(y, r),
        "spearman_low": rho_low, "spearman_high": rho_high,
        "weighted_kappa": float(cohen_kappa_score(y, r, labels=[1, 2, 3], weights="quadratic")),
        "rule_higher": int((gap > 0).sum()),
        "rule_lower": int((gap < 0).sum()),
        "off_by_two": int((np.abs(gap) == 2).sum()),
    }


def score_sets(sets: dict[str, pd.DataFrame]) -> pd.DataFrame:
    """One row per clause per set, with each rule version's bucket and rule id."""
    frames = []
    for name, frame in sets.items():
        out = frame[["review_id", "contract_id", "category", "label", "label_source"]].copy()
        out.insert(0, "set", name)
        for version, rules in RULE_VERSIONS.items():
            results = score(rules, frame["category"], frame["spans"])
            out[f"{version}_bucket"] = [r.level for r in results]
            out[f"{version}_rule_id"] = [r.rule_id for r in results]
        out["current_rationale"] = [r.rationale for r in score(risk_rules, frame["category"],
                                                               frame["spans"])]
        frames.append(out)
    return pd.concat(frames, ignore_index=True)


def summarise(clauses: pd.DataFrame) -> tuple[pd.DataFrame, pd.DataFrame, pd.DataFrame]:
    overall, per_category, confusion = [], [], []
    for name, version in product(clauses["set"].unique(), RULE_VERSIONS):
        rows = clauses.loc[clauses["set"] == name]
        levels = rows.loc[:, f"{version}_bucket"]
        overall.append({"set": name, "rules": version, **agreement_metrics(rows["label"], levels)})
        gap = levels.map(BUCKET_ORDER) - rows["label"].map(BUCKET_ORDER)
        for category in risk_rules.RULES:
            mask = rows["category"] == category
            per_category.append({
                "set": name, "rules": version, "category": category, "n": int(mask.sum()),
                "agree": int((gap[mask] == 0).sum()),
                "rule_higher": int((gap[mask] > 0).sum()), "rule_lower": int((gap[mask] < 0).sum()),
            })
        table = pd.crosstab(levels, rows["label"]).reindex(
            index=LEVELS, columns=LEVELS, fill_value=0)
        table.index.name, table.columns.name = "rule", None
        confusion.append(table.reset_index().assign(set=name, rules=version))
    per_category = pd.DataFrame(per_category)
    per_category["agreement"] = per_category["agree"] / per_category["n"]
    return pd.DataFrame(overall), per_category, pd.concat(confusion, ignore_index=True)


def notice_sensitivity(clauses: pd.DataFrame, sets: dict[str, pd.DataFrame]) -> pd.DataFrame:
    """Re-score Termination for Convenience at each notice threshold, per rule version."""
    val = load_spans("val")
    val = val[val["category"] == NOTICE_CATEGORY].reset_index(drop=True)
    rows = []
    for version, rules in RULE_VERSIONS.items():
        at_default = pd.Series([r.level for r in score(rules, val["category"], val["spans"])])
        for days in NOTICE_DAYS:
            config = replace(rules.DEFAULT_CONFIG, min_safe_notice_days=days)
            levels = pd.Series([r.level for r in score(rules, val["category"], val["spans"], config)])
            row = {"rules": version, "notice_days": days,
                   "chosen": days == rules.DEFAULT_CONFIG.min_safe_notice_days,
                   "val_clauses": len(val),
                   **{f"val_{level}": int((levels == level).sum()) for level in LEVELS},
                   "val_moved_vs_chosen": int((levels != at_default).sum())}
            for name, frame in sets.items():
                tfc = frame.loc[frame["category"] == NOTICE_CATEGORY]
                tfc_levels = pd.Series([r.level for r in score(rules, tfc["category"],
                                                               tfc["spans"], config)])
                labels = tfc["label"].reset_index(drop=True)
                # Overall agreement with only the Termination clauses re-scored.
                base = clauses[(clauses["set"] == name)
                               & (clauses["category"] != NOTICE_CATEGORY)]
                agree_other = int((base[f"{version}_bucket"] == base["label"]).sum())
                row[f"{name}_tfc_agree"] = int((tfc_levels == labels).sum())
                row[f"{name}_tfc_n"] = len(tfc)
                row[f"{name}_agreement"] = ((agree_other + row[f"{name}_tfc_agree"])
                                            / (len(base) + len(tfc)))
            rows.append(row)
    return pd.DataFrame(rows)


# --- output -----------------------------------------------------------------------

def markdown(frame: pd.DataFrame) -> str:
    lines = ["| " + " | ".join(map(str, frame.columns)) + " |", "|" + "---|" * len(frame.columns)]
    for _, row in frame.iterrows():
        cells = [f"{v:.3f}" if isinstance(v, float) else str(v) for v in row]
        lines.append("| " + " | ".join(cells) + " |")
    return "\n".join(lines)


def tables_markdown(overall: pd.DataFrame, per_category: pd.DataFrame,
                    sensitivity: pd.DataFrame) -> str:
    shown = overall.assign(
        agreement_95=[f"{a:.2f} ({lo:.2f}–{hi:.2f})" for a, lo, hi in
                      zip(overall["agreement"], overall["agreement_low"], overall["agreement_high"])],
        spearman_95=[f"{s:.2f} ({lo:.2f}–{hi:.2f})" for s, lo, hi in
                     zip(overall["spearman"], overall["spearman_low"], overall["spearman_high"])])
    cols = ["set", "rules", "n", "agreement_95", "spearman_95", "weighted_kappa",
            "rule_higher", "rule_lower", "off_by_two"]
    wide = per_category.pivot_table(index="category", columns=["set", "rules"],
                                    values="agree", aggfunc="sum")
    wide = wide.reindex(columns=[(s, r) for s in per_category["set"].unique()
                                 for r in RULE_VERSIONS])
    wide.columns = [f"{s} {r}" for s, r in wide.columns]
    n = per_category.drop_duplicates(["set", "category"]).pivot(
        index="category", columns="set", values="n")
    wide = wide.astype(int).astype(str)
    for column in wide.columns:
        wide[column] = wide[column] + "/" + n[column.split()[0]].astype(int).astype(str)
    sections = [
        "### Agreement with labels (95% bootstrap interval)\n\n" + markdown(shown.loc[:, cols]),
        "### Agreement by category (clauses agreeing / labelled)\n\n"
        + markdown(wide.reindex(list(risk_rules.RULES)).reset_index()),
        "### Notice-day sensitivity (Termination for Convenience)\n\n" + markdown(sensitivity),
    ]
    return "\n\n".join(sections) + "\n"


def write_outputs(out: Path, clauses, overall, per_category, confusion, sensitivity) -> None:
    out.mkdir(parents=True, exist_ok=True)
    clauses.to_csv(out / "clauses.csv", index=False)
    overall.round(4).to_csv(out / "agreement.csv", index=False)
    per_category.round(4).to_csv(out / "agreement_by_category.csv", index=False)
    confusion.to_csv(out / "confusion.csv", index=False)
    sensitivity.round(4).to_csv(out / "notice_sensitivity.csv", index=False)
    disagree = clauses[(clauses["current_bucket"] != clauses["label"])]
    disagree.to_csv(out / "disagreements_current.csv", index=False)
    (out / "tables.md").write_text(tables_markdown(overall, per_category, sensitivity),
                                   encoding="utf-8")
    config = {
        "issue": 34,
        "sets": {name: int((clauses["set"] == name).sum()) for name in clauses["set"].unique()},
        "label_sources": clauses.groupby("set")["label_source"].unique().apply(list).to_dict(),
        "rule_versions": {"v1": "scripts/risk_rules_v1.py (risk_rules.py at b7f7154)",
                          "current": "scripts/risk_rules.py"},
        "bootstrap": {"resamples": N_BOOTSTRAP, "seed": BOOTSTRAP_SEED, "interval": 0.95},
        "weighted_kappa": "Cohen's kappa, quadratic weights, Low/Medium/High",
        "notice_days": NOTICE_DAYS,
        "holdout_sample": {"per_category": PER_CATEGORY, "per_bucket": PER_BUCKET, "seed": SEED,
                           "excludes": "contracts and categories in the original review set"},
        "test_set": "not used",
    }
    (out / "config.json").write_text(json.dumps(config, indent=2) + "\n", encoding="utf-8")


def main() -> None:
    parser = argparse.ArgumentParser(description=(__doc__ or "").split("\n\n")[0])
    parser.add_argument("step", choices=["sample", "validate"])
    parser.add_argument("--holdout-set", type=Path, default=HOLDOUT_SET)
    parser.add_argument("--output-dir", type=Path, default=OUTPUT_DIR)
    parser.add_argument("--force", action="store_true", help="overwrite an existing holdout sheet")
    args = parser.parse_args()

    if args.step == "sample":
        if args.holdout_set.exists() and not args.force:
            raise SystemExit(f"{args.holdout_set} exists and may already hold labels. "
                             "Use --force to redraw it.")
        holdout = sample(pd.read_csv(REVIEW_SET, dtype=str))
        args.holdout_set.parent.mkdir(parents=True, exist_ok=True)
        holdout.to_csv(args.holdout_set, index=False)
        print(f"wrote {len(holdout)} clauses to {args.holdout_set}")
        return

    sets = load_labelled_sets(holdout_path=args.holdout_set)
    clauses = score_sets(sets)
    overall, per_category, confusion = summarise(clauses)
    sensitivity = notice_sensitivity(clauses, sets)
    write_outputs(args.output_dir, clauses, overall, per_category, confusion, sensitivity)
    print((args.output_dir / "tables.md").read_text(encoding="utf-8"))
    print(f"Wrote results to {args.output_dir}")


if __name__ == "__main__":
    main()
