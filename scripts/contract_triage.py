"""Contract triage: roll clause risk levels up into a contract score and priority (issue #35).

Reads the per-clause levels written by ``run_risk_rules.py`` and writes, per contract:

    score     0-100: sum of (level points x clause weight) over the six rule categories,
              scaled to the maximum. Level points: High 3, Medium 2, Low 1, not detected 0.
    priority  Critical          High clauses in two or more tier-1 categories
              High              any other High clause (including one tier-1 High)
              Needs human read  no High found, but fewer than MIN_DETECTED categories detected
              Medium            no High, at least one Medium
              Low               every detected clause is Low

Weights are the team's own judgment of what costs most if missed, not an Accenture rule:
tier 1 (3) Cap on Liability, IP Ownership Assignment, Change of Control; tier 2 (2)
Termination for Convenience, Exclusivity; tier 3 (1) Anti-Assignment. Priority follows the
worst clause so one dangerous clause cannot be averaged away; the score orders contracts
inside a priority. A category that was not detected adds 0, never a Low point, so "not
found" is not treated as "safe" (the classifier misses clauses).

    python scripts/contract_triage.py          # reads results/risk_rules/sample_outputs.csv

Writes to ``results/contract_triage/``: contract_priority.csv and TRIAGE_REPORT.md.
"""
from __future__ import annotations

from pathlib import Path

import pandas as pd

from risk_rules import LEVEL_SCORE

PROJECT_DIR = Path(__file__).resolve().parents[1]
INPUT = PROJECT_DIR / "results" / "risk_rules" / "sample_outputs.csv"
OUTPUT_DIR = PROJECT_DIR / "results" / "contract_triage"
PRIORITY_ORDER = ["Critical", "High", "Needs human read", "Medium", "Low"]
WEIGHTS = {"Cap on Liability": 3, "IP Ownership Assignment": 3, "Change of Control": 3,
           "Termination for Convenience": 2, "Exclusivity": 2, "Anti-Assignment": 1}
TIER1 = {c for c, w in WEIGHTS.items() if w == 3}
MIN_DETECTED = 3  # placeholder cut-off: below this, "not found" is too likely a classifier miss
MIN_CRITICAL = 2  # tier-1 High clauses needed for Critical; 1 made 43% of the validation sample Critical
MAX_POINTS = 3 * sum(WEIGHTS.values())


def priority_of(levels: dict[str, str]) -> str:
    """``levels`` maps each detected category to its level."""
    highs = {c for c, v in levels.items() if v == "High"}
    if len(highs & TIER1) >= MIN_CRITICAL:
        return "Critical"
    if highs:
        return "High"
    if len(levels) < MIN_DETECTED:
        return "Needs human read"
    return "Medium" if "Medium" in levels.values() else "Low"


def triage(clauses: pd.DataFrame, contract_ids=None) -> pd.DataFrame:
    """One row per contract, ranked: priority first, then score, then High count.

    ``contract_ids`` lists every contract to rank. A contract with no detected rule category
    has no rows in ``clauses``; listing it keeps it in the output (Needs human read, score 0)
    instead of silently dropping it. By default only contracts in ``clauses`` are ranked.
    """
    groups = dict(tuple(clauses.groupby("contract_id")))
    ids = sorted(groups) if contract_ids is None else list(dict.fromkeys(contract_ids))
    rows = []
    for contract_id in ids:
        group = groups.get(contract_id, clauses.iloc[0:0])
        levels = dict(zip(group["category"], group["level"]))
        vals = list(levels.values())
        points = group["category"].map(WEIGHTS) * group["level"].map(LEVEL_SCORE)
        top = group.assign(p=points).sort_values("p", ascending=False)
        rows.append({
            "contract_id": contract_id,
            "priority": priority_of(levels),
            "score": round(100 * points.sum() / MAX_POINTS),
            "n_high": vals.count("High"),
            "n_medium": vals.count("Medium"),
            "n_low": vals.count("Low"),
            "n_not_detected": len(WEIGHTS) - len(group),
            "drivers": "; ".join(f"{r.category} ({r.level})" for r in top.head(3).itertuples() if r.level != "Low"),
        })
    out = pd.DataFrame(rows, columns=["contract_id", "priority", "score", "n_high", "n_medium", "n_low",
                                      "n_not_detected", "drivers"])
    out["_band"] = out["priority"].map(PRIORITY_ORDER.index)
    out = out.sort_values(["_band", "score", "n_high"], ascending=[True, False, False]).drop(columns="_band")
    out.insert(0, "rank", range(1, len(out) + 1))
    return out.reset_index(drop=True)


def report(ranked: pd.DataFrame) -> str:
    counts = ranked["priority"].value_counts().reindex(PRIORITY_ORDER, fill_value=0)
    short = lambda c: c if len(c) <= 52 else c[:49] + "..."
    lines = [
        "# Contract Triage: sample report", "",
        f"Validation contracts with at least one detected rule category: **{len(ranked)}**. "
        "Input is the human-annotated spans scored by Risk Rules (no classifier errors), so this shows the "
        "roll-up logic, not end-to-end accuracy.", "",
        "## How the contract score and priority work", "",
        "- Level points: High 3, Medium 2, Low 1, not detected 0, times a clause weight (our judgment of cost if missed, not an Accenture rule):",
        "  tier 1 = 3 (Cap on Liability, IP Ownership Assignment, Change of Control), tier 2 = 2 (Termination for Convenience, Exclusivity), tier 3 = 1 (Anti-Assignment).",
        "- Score = points / maximum, as 0-100.",
        "- **Critical**: High clauses in two or more tier-1 categories. **High**: any other High clause, including a single tier-1 High. "
        f"**Needs human read**: no High found but fewer than {MIN_DETECTED} of {len(WEIGHTS)} categories detected (a placeholder cut-off). "
        "**Medium**: no High, at least one Medium. **Low**: every detected clause is Low.",
        "- The score orders contracts inside a priority; ties break on the number of High clauses.",
        "- A category that was not detected adds 0, never a Low point, so missing is not read as safe.", "",
        "## Priority distribution", "", "| Priority | Contracts |", "|---|---|",
        *[f"| {p} | {counts[p]} |" for p in PRIORITY_ORDER], "",
        "## Review first: top 10", "",
        "| Rank | Contract | Priority | Score | High | Medium | Low | Not detected | Drivers |",
        "|---|---|---|---|---|---|---|---|---|",
        *[f"| {r.rank} | {short(r.contract_id)} | {r.priority} | {r.score} | {r.n_high} | {r.n_medium} | {r.n_low} | {r.n_not_detected} | {r.drivers} |"
          for r in ranked.head(10).itertuples()], "",
        "## Limits", "",
        "- Rule levels over-flag (15 of 16 disagreements with the reviewer were rules rating riskier), so Critical and High are triage signals, not verdicts.",
        "- Weights and the detection cut-off are team judgment; confirm with the advisor when possible.",
        "- Uses annotated spans; wiring in the classifier's detections is the end-to-end pipeline task.", "",
    ]
    return "\n".join(lines)


def main() -> None:
    ranked = triage(pd.read_csv(INPUT))
    OUTPUT_DIR.mkdir(parents=True, exist_ok=True)
    ranked.to_csv(OUTPUT_DIR / "contract_priority.csv", index=False)
    (OUTPUT_DIR / "TRIAGE_REPORT.md").write_text(report(ranked), encoding="utf-8")
    print(ranked["priority"].value_counts().to_dict())


if __name__ == "__main__":
    main()
