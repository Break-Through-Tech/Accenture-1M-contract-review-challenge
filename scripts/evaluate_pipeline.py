"""Score an end-to-end pipeline run against the annotated spans (task 12A).

The reference for every stage is what the same downstream code makes of the human
annotations: gold detection = the category has an annotated span; gold level =
``score_clause`` on the annotated spans (as in run_risk_rules.py); gold priority =
``contract_triage`` on those gold levels. So a disagreement is caused by the classifier or
the evidence step, never by the rules themselves (Risk Validation, #34, covers those).

    python scripts/pipeline.py --split val          # first
    python scripts/evaluate_pipeline.py             # reads results/pipeline/val

Also runs a held-out check of the evidence step on the train split: the chunks that hold
an annotated span are treated as flagged and the evidence step picks sentences from them.
The evidence cue words were tuned on validation, so this is the check that they generalise.

Writes EVALUATION.md and evaluation_*.csv next to the pipeline outputs.
"""
from __future__ import annotations

import argparse
import json
from pathlib import Path

import numpy as np
import pandas as pd

from contract_triage import PRIORITY_ORDER, triage
from pipeline import MODEL_DIR, OUTPUT_DIR, PROCESSED_DIR, find_evidence
from risk_rules import RULES, score_clause

LEVELS = ["High", "Medium", "Low", "Unknown"]


def gold_spans(split: str) -> pd.DataFrame:
    """One row per contract and rule category with an annotated span: spans and gold level."""
    splits = pd.read_csv(PROCESSED_DIR / "splits.csv")
    keep = set(splits.loc[splits["split"] == split, "contract_id"])
    rows = []
    with (PROCESSED_DIR / "annotations.jsonl").open(encoding="utf-8") as file:
        for line in file:
            row = json.loads(line)
            if row["contract_id"] in keep and row["category"] in RULES and row["has_annotation"]:
                anns = sorted(row["annotations"], key=lambda a: a["start"])
                rows.append({"contract_id": row["contract_id"], "category": row["category"],
                             "spans": [(a["start"], a["end"]) for a in anns],
                             "texts": [a["text"] for a in anns]})
    gold = pd.DataFrame(rows)
    gold["level"] = [score_clause(c, t).level for c, t in zip(gold["category"], gold["texts"])]
    return gold


def _overlaps(spans_a, spans_b) -> bool:
    return any(s < ge and e > gs for s, e in spans_a for gs, ge in spans_b)


def prf(tp: int, fp: int, fn: int) -> dict:
    p = tp / (tp + fp) if tp + fp else 0.0
    r = tp / (tp + fn) if tp + fn else 0.0
    return {"precision": round(p, 3), "recall": round(r, 3), "f1": round(2 * p * r / (p + r) if p + r else 0.0, 3)}


def detection_table(clause_risk: pd.DataFrame, gold: pd.DataFrame) -> pd.DataFrame:
    rows = []
    for category in RULES:
        pred = set(clause_risk.loc[clause_risk["category"] == category, "contract_id"])
        true = set(gold.loc[gold["category"] == category, "contract_id"])
        tp, fp, fn = len(pred & true), len(pred - true), len(true - pred)
        rows.append({"category": category, "gold": len(true), "detected": len(pred), "tp": tp, "fp": fp,
                     "fn": fn, **prf(tp, fp, fn)})
    out = pd.DataFrame(rows).set_index("category")
    tot = out[["gold", "detected", "tp", "fp", "fn"]].sum()
    out.loc["All six (micro)"] = {**tot.to_dict(), **prf(tot["tp"], tot["fp"], tot["fn"])}
    return out


def evidence_table(evidence: pd.DataFrame, clause_risk: pd.DataFrame, gold: pd.DataFrame) -> pd.DataFrame:
    """For correctly detected clauses: does an evidence sentence overlap an annotated span,
    and does the level match the gold level?"""
    ev = {k: list(zip(g["start"], g["end"])) for k, g in evidence.groupby(["contract_id", "category"])}
    risk = clause_risk.set_index(["contract_id", "category"])
    rows = []
    for g in gold.itertuples():
        key = (g.contract_id, g.category)
        if key not in risk.index:
            continue
        rows.append({"category": g.category, "evidence_found": key in ev,
                     "evidence_on_gold_span": _overlaps(ev.get(key, []), g.spans),
                     "level_matches_gold": risk.loc[key, "level"] == g.level})
    frame = pd.DataFrame(rows)
    out = frame.groupby("category").agg(correct_detections=("category", "size"),
                                        evidence_found=("evidence_found", "mean"),
                                        evidence_on_gold_span=("evidence_on_gold_span", "mean"),
                                        level_matches_gold=("level_matches_gold", "mean")).reindex(list(RULES))
    out.loc["All six"] = [len(frame), frame["evidence_found"].mean(), frame["evidence_on_gold_span"].mean(),
                          frame["level_matches_gold"].mean()]
    return out.round(3).astype({"correct_detections": int})


def level_confusion(clause_risk: pd.DataFrame, gold: pd.DataFrame, contract_ids) -> pd.DataFrame:
    """Every contract x rule category; not detected / not annotated is Unknown."""
    pred = clause_risk.set_index(["contract_id", "category"])["level"]
    true = gold.set_index(["contract_id", "category"])["level"]
    index = pd.MultiIndex.from_product([list(contract_ids), list(RULES)])
    both = pd.DataFrame({"gold": true.reindex(index).fillna("Unknown"),
                         "pipeline": pred.reindex(index).fillna("Unknown")})
    return pd.crosstab(both["gold"], both["pipeline"]).reindex(index=LEVELS, columns=LEVELS, fill_value=0)


def priority_comparison(scores: pd.DataFrame, gold: pd.DataFrame) -> tuple[pd.DataFrame, dict]:
    gold_scores = triage(gold[["contract_id", "category", "level"]], contract_ids=scores["contract_id"])
    both = scores.set_index("contract_id")[["priority", "score"]].join(
        gold_scores.set_index("contract_id")[["priority", "score"]], lsuffix="_pipeline", rsuffix="_gold")
    confusion = pd.crosstab(both["priority_gold"], both["priority_pipeline"]).reindex(
        index=PRIORITY_ORDER, columns=PRIORITY_ORDER, fill_value=0)
    band = both[["priority_pipeline", "priority_gold"]].apply(lambda s: s.map(PRIORITY_ORDER.index))
    gold_urgent = both["priority_gold"].isin(["Critical", "High"])
    summary = {
        "contracts": len(both),
        "same_priority": round(float((both["priority_pipeline"] == both["priority_gold"]).mean()), 3),
        "within_one_band": round(float(((band["priority_pipeline"] - band["priority_gold"]).abs() <= 1).mean()), 3),
        "score_spearman": round(float(both["score_pipeline"].corr(both["score_gold"], method="spearman")), 3),
        "score_mean_abs_diff": round(float((both["score_pipeline"] - both["score_gold"]).abs().mean()), 1),
        "gold_critical_or_high": int(gold_urgent.sum()),
        "of_those_pipeline_critical_or_high": int(both.loc[gold_urgent, "priority_pipeline"]
                                                  .isin(["Critical", "High"]).sum()),
    }
    return confusion, summary


def heldout_evidence(split: str = "train", model_dir: Path = MODEL_DIR) -> pd.DataFrame:
    """The evidence step on gold-flagged chunks of a split it was not tuned on."""
    from baseline_tfidf import chunk_char_bounds
    from load_dataset import load_contracts
    from transformers import AutoTokenizer

    gold = gold_spans(split)
    texts = load_contracts().set_index("contract_id")["text"]
    tokenizer = AutoTokenizer.from_pretrained(model_dir)
    tokenizer.model_max_length = 10**9
    rows = []
    for cid, group in gold.groupby("contract_id"):
        text = texts[cid]
        offsets = tokenizer(text, add_special_tokens=False, return_offsets_mapping=True)["offset_mapping"]
        bounds = chunk_char_bounds(offsets)
        for category, spans, gold_level in zip(group["category"], group["spans"], group["level"]):
            category = str(category)
            flagged = [(s, e, 1.0, i) for i, (s, e, _) in enumerate(bounds) if _overlaps([(s, e)], spans)]
            ev = find_evidence(text, category, flagged)
            level = score_clause(category, [r["text"].strip() for r in ev]).level if ev else "Medium"
            rows.append({"category": category, "evidence_found": bool(ev),
                         "evidence_on_gold_span": _overlaps([(r["start"], r["end"]) for r in ev], spans),
                         "level_matches_gold": level == gold_level})
    frame = pd.DataFrame(rows)
    out = frame.groupby("category").agg(clauses=("category", "size"), evidence_found=("evidence_found", "mean"),
                                        evidence_on_gold_span=("evidence_on_gold_span", "mean"),
                                        level_matches_gold=("level_matches_gold", "mean")).reindex(list(RULES))
    out.loc["All six"] = [len(frame), *frame[["evidence_found", "evidence_on_gold_span",
                                              "level_matches_gold"]].mean()]
    return out.round(3).astype({"clauses": int})


def md(frame: pd.DataFrame) -> str:
    frame = frame.reset_index()
    head = "| " + " | ".join(map(str, frame.columns)) + " |"
    body = ["| " + " | ".join(str(v) for v in row) + " |" for row in frame.to_numpy()]
    return "\n".join([head, "|" + "---|" * len(frame.columns), *body])


def main() -> None:
    parser = argparse.ArgumentParser(description=(__doc__ or "").split("\n\n")[0])
    parser.add_argument("--run-dir", type=Path, default=OUTPUT_DIR / "val")
    parser.add_argument("--split", default="val", choices=["train", "val", "test"])
    parser.add_argument("--skip-heldout", action="store_true", help="skip the train-split evidence check")
    args = parser.parse_args()

    clause_risk = pd.read_csv(args.run_dir / "clause_risk.csv")
    evidence = pd.read_csv(args.run_dir / "evidence.csv")
    scores = pd.read_csv(args.run_dir / "contract_scores.csv")
    gold = gold_spans(args.split)
    gold = gold[gold["contract_id"].isin(scores["contract_id"])]

    detection = detection_table(clause_risk, gold)
    ev = evidence_table(evidence, clause_risk, gold)
    levels = level_confusion(clause_risk, gold, scores["contract_id"])
    priority, summary = priority_comparison(scores, gold)
    heldout = None if args.skip_heldout else heldout_evidence("train")

    detection.to_csv(args.run_dir / "evaluation_detection.csv")
    ev.to_csv(args.run_dir / "evaluation_evidence.csv")
    levels.to_csv(args.run_dir / "evaluation_level_confusion.csv")
    priority.to_csv(args.run_dir / "evaluation_priority_confusion.csv")
    if heldout is not None:
        heldout.to_csv(args.run_dir / "evaluation_evidence_heldout_train.csv")
    (args.run_dir / "evaluation_summary.json").write_text(json.dumps(summary, indent=2) + "\n", encoding="utf-8")

    agree = np.trace(levels.to_numpy()) / levels.to_numpy().sum()
    lines = [
        f"# End-to-end pipeline evaluation ({args.split})", "",
        f"{summary['contracts']} {args.split} contracts, run from cleaned text through the classifier, evidence step, "
        "risk rules and triage. Each stage is compared with what the same downstream code makes of the "
        "annotated spans, so differences come from the classifier and the evidence step, not from the rules.", "",
        "## 1. Detection (contract level, six rule categories)", "", md(detection), "",
        "## 2. Evidence and clause level, on correctly detected clauses", "",
        "`evidence_on_gold_span`: an evidence sentence overlaps an annotated span. "
        "`level_matches_gold`: the pipeline's level equals the level of the annotated spans.", "", md(ev), "",
        "## 3. Clause level, every contract x category", "",
        f"Rows are the gold level, columns the pipeline's; Unknown = not detected / not annotated. "
        f"Exact agreement: **{agree:.3f}**.", "", md(levels), "",
        "## 4. Contract priority", "",
        f"- Same priority as the gold-span triage: **{summary['same_priority']:.3f}**; within one band: "
        f"{summary['within_one_band']:.3f}.",
        f"- Contract score: Spearman {summary['score_spearman']:.3f} with the gold-span score; "
        f"mean absolute difference {summary['score_mean_abs_diff']} points.",
        f"- Of {summary['gold_critical_or_high']} contracts the gold spans put at Critical or High, the pipeline puts "
        f"{summary['of_those_pipeline_critical_or_high']} there too.", "",
        "Rows gold priority, columns pipeline priority:", "", md(priority), "",
    ]
    if heldout is not None:
        lines += [
            "## 5. Held-out check of the evidence step (train split)", "",
            "The evidence cue words were tuned on validation. Here the chunks holding an annotated span are "
            "treated as flagged, so this measures the evidence step alone on contracts it was not tuned on.", "",
            md(heldout), "",
        ]
    lines += [
        "## Reading these numbers", "",
        "- The classifier's per-category thresholds were also picked on validation, so detection here is "
        "slightly optimistic; the test split is kept for the final score.",
        "- Gold levels are the rules applied to annotated spans, not an advisor's judgment; agreement with "
        "people is in results/risk_validation/.", "",
    ]
    (args.run_dir / "EVALUATION.md").write_text("\n".join(lines), encoding="utf-8")
    print("\n".join(lines))


if __name__ == "__main__":
    main()
