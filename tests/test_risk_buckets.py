"""Test examples for the Low / Medium / High buckets (issue 10A).

Each category in RISK_DESIGN.md gets clauses written to match its Low, Medium
and High columns, run through Risk Rules v1. The boundary tests pin the
thresholds chosen in scripts/risk_buckets.py: a value one step either side of
each threshold must land in the bucket RISK_BUCKETS.md says it should.
"""
from dataclasses import replace

import pytest

import risk_buckets as rbk
from risk_rules import DEFAULT_CONFIG, RULES, score_clause

EXAMPLES = [
    # Cap on Liability
    ("Cap on Liability", "Low",
     "Neither party's total liability under this Agreement shall exceed the fees paid or "
     "payable in the twelve (12) months preceding the claim."),
    ("Cap on Liability", "Medium",
     "Except for breaches of confidentiality, neither party's liability shall exceed the "
     "fees paid in the three (3) months preceding the claim."),
    ("Cap on Liability", "High",
     "In no event shall Supplier's liability exceed the amounts paid by Customer in the "
     "six (6) months before the claim. Customer's liability shall be unlimited."),
    # Termination for Convenience
    ("Termination for Convenience", "Low",
     "Either party may terminate this Agreement for convenience upon ninety (90) days' "
     "prior written notice."),
    ("Termination for Convenience", "Medium",
     "Either party may terminate this Agreement for any reason upon thirty (30) days' "
     "written notice."),
    ("Termination for Convenience", "High",
     "Company may terminate this Agreement at any time, for any reason, upon fifteen (15) "
     "days' written notice to Vendor."),
    # Change of Control
    ("Change of Control", "Low",
     "Each party shall notify the other in writing within ten days after a change of "
     "control of such party."),
    ("Change of Control", "Medium",
     "Upon a change of control, the parties shall meet to renegotiate the pricing terms "
     "in good faith."),
    ("Change of Control", "High",
     "If Distributor undergoes a Change of Control, Supplier may terminate this Agreement "
     "immediately upon written notice."),
    # Anti-Assignment
    ("Anti-Assignment", "Low",
     "Neither party may assign this Agreement without the other party's prior written "
     "consent, except that either party may assign it without consent to an Affiliate or "
     "to a successor in a merger or sale of substantially all of its assets."),
    ("Anti-Assignment", "Medium",
     "Neither party may assign this Agreement without the prior written consent of the "
     "other party, such consent not to be unreasonably withheld."),
    ("Anti-Assignment", "High",
     "Licensee shall not assign this Agreement without the prior written consent of "
     "Licensor, which Licensor may withhold in its sole discretion."),
    # Exclusivity
    ("Exclusivity", "Low",
     "For a period of six (6) months, Distributor shall be the exclusive distributor in "
     "the Territory."),
    ("Exclusivity", "Medium",
     "During the Term, Distributor shall be the exclusive distributor of the Products in "
     "the Territory, subject to meeting the minimum purchase requirements."),
    ("Exclusivity", "High",
     "During the Term, Customer shall purchase all of its requirements exclusively from "
     "Supplier and shall not purchase competing products from any third party."),
    # IP Ownership Assignment (Low = "we own the work product" needs party
    # perspective, which text rules cannot see; see RISK_BUCKETS.md)
    ("IP Ownership Assignment", "Medium",
     "Contractor hereby assigns to Company all right, title and interest in the "
     "Deliverables, but Contractor retains ownership of its pre-existing technology."),
    ("IP Ownership Assignment", "High",
     "Contractor hereby assigns to Company all right, title and interest in any and all "
     "inventions, including any pre-existing intellectual property incorporated therein."),
]

@pytest.mark.parametrize("category,expected,text", EXAMPLES,
                         ids=[f"{c}-{b}" for c, b, _ in EXAMPLES])
def test_design_examples_land_in_their_bucket(category, expected, text):
    result = score_clause(category, text, config=rbk.BUCKET_CONFIG)
    assert result.level == expected, f"{result.rule_id}: {result.rationale}"


def test_every_rule_category_has_examples():
    assert {c for c, _, _ in EXAMPLES} == set(RULES)


def test_bucket_thresholds_match_risk_rules_defaults():
    assert rbk.BUCKET_CONFIG == DEFAULT_CONFIG
    assert rbk.BUCKET_CONFIG.min_safe_notice_days == 60
    assert rbk.BUCKET_CONFIG.min_safe_cap_months == 12
    assert rbk.BUCKET_CONFIG.max_short_exclusivity_months == 12
    assert rbk.BUCKET_CONFIG.broad_carve_out_count == 3


# --- boundaries ---------------------------------------------------------------------

@pytest.mark.parametrize("days,expected", [(59, "Medium"), (60, "Low"), (90, "Low")])
def test_mutual_termination_notice_boundary(days, expected):
    text = f"Either party may terminate this Agreement for convenience upon {days} days' written notice."
    assert score_clause("Termination for Convenience", text).level == expected


@pytest.mark.parametrize("days,expected", [(59, "High"), (60, "Medium")])
def test_one_sided_termination_notice_boundary(days, expected):
    text = f"Company may terminate this Agreement for any reason upon {days} days' written notice."
    assert score_clause("Termination for Convenience", text).level == expected


@pytest.mark.parametrize("months,expected", [(11, "Medium"), (12, "Low"), (24, "Low")])
def test_mutual_cap_months_boundary(months, expected):
    text = (f"Neither party's total liability shall exceed the fees paid or payable in the "
            f"{months} months preceding the claim.")
    assert score_clause("Cap on Liability", text).level == expected


# Past 12 months with no minimums or exit the table says "locked in", so the
# step is Low -> High with no Medium in between.
@pytest.mark.parametrize("months,expected", [(12, "Low"), (13, "High")])
def test_short_exclusivity_boundary(months, expected):
    text = (f"For a period of {months} months, Distributor shall be the exclusive distributor "
            f"in the Territory.")
    assert score_clause("Exclusivity", text).level == expected


def test_moving_the_notice_threshold_moves_the_bucket():
    text = "Either party may terminate this Agreement upon 45 days' written notice."
    assert score_clause("Termination for Convenience", text).level == "Medium"
    looser = replace(rbk.BUCKET_CONFIG, min_safe_notice_days=30)
    assert score_clause("Termination for Convenience", text, config=looser).level == "Low"


@pytest.mark.parametrize("text", [None, "", "   "])
def test_undetected_clause_is_unknown_not_low(text):
    result = score_clause("Change of Control", text)
    assert result.level == "Unknown"
    assert result.score == 0


def test_highest_span_wins_when_a_category_appears_twice():
    spans = ["Either party may terminate upon ninety (90) days' notice.",
             "Company may terminate at any time upon ten (10) days' notice."]
    result = score_clause("Termination for Convenience", spans)
    assert result.level == "High"
    assert result.span_levels == ("Low", "High")
