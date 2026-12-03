import pandas as pd

from contract_triage import MAX_POINTS, priority_of, triage


def clauses(rows):
    return pd.DataFrame(rows, columns=["contract_id", "category", "level"])


def test_priority_bands():
    assert priority_of({"Cap on Liability": "High", "Change of Control": "High"}) == "Critical"
    assert priority_of({"Cap on Liability": "High"}) == "High"  # one tier-1 High is not enough
    assert priority_of({"Anti-Assignment": "High", "Exclusivity": "Low", "Cap on Liability": "Low"}) == "High"
    assert priority_of({"Exclusivity": "Medium", "Cap on Liability": "Low"}) == "Needs human read"
    three = {"Exclusivity": "Low", "Cap on Liability": "Low", "Anti-Assignment": "Low"}
    assert priority_of(three) == "Low"
    assert priority_of({**three, "Exclusivity": "Medium"}) == "Medium"


def test_ranking_and_score():
    df = clauses([
        ("low", "Exclusivity", "Low"), ("low", "Cap on Liability", "Low"), ("low", "Anti-Assignment", "Low"),
        ("crit", "Cap on Liability", "High"), ("crit", "Change of Control", "High"),
        ("hi", "Anti-Assignment", "High"),
    ])
    out = triage(df).set_index("contract_id")
    assert list(triage(df)["contract_id"]) == ["crit", "hi", "low"]
    assert out.loc["crit", "score"] == round(100 * 18 / MAX_POINTS)  # two tier-1 Highs: 2 x (3 x 3)
    assert out.loc["crit", "n_not_detected"] == 4
