"""Tests for the risk-rules fixes that came out of the advisor review (#33) and Risk Buckets (#32)."""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))

from risk_rules import score_clause  # noqa: E402


def level(category, text, aliases=()):
    return score_clause(category, text, aliases)


# --- Fix 1: ASG-L1 only fires on a real carve-out -------------------------------------

def test_successors_boilerplate_is_not_a_free_transfer():
    text = ("This Agreement shall be binding on the successors and assigns of the parties; no party may "
            "assign this Agreement by operation of law or otherwise without the consent of the other party.")
    r = level("Anti-Assignment", text)
    assert (r.level, r.rule_id) == ("Medium", "ASG-M3")


def test_mutual_carve_out_after_except_is_low():
    r = level("Anti-Assignment", "Neither party may assign this Agreement without consent, except to an affiliate.")
    assert (r.level, r.rule_id) == ("Low", "ASG-L1")


def test_carve_out_for_one_named_party_is_not_low():
    text = ("Neither Party shall assign without the prior written consent of the other Party, such consent not to "
            "be unreasonably withheld, except where such assignment is by CPDC to any successor or subsidiary.")
    r = level("Anti-Assignment", text)
    assert (r.level, r.rule_id) == ("Medium", "ASG-M1")
    assert r.facts["carve_out_only_for"] == ["CPDC"]


def test_carve_out_for_the_reviewer_is_low():
    text = ("Neither Party shall assign without the prior written consent of the other Party, such consent not to "
            "be unreasonably withheld, except where such assignment is by CPDC to any successor or subsidiary.")
    r = level("Anti-Assignment", text, ("CPDC",))
    assert (r.level, r.rule_id) == ("Low", "ASG-L1")


# --- Fix 2: know-how and base formulas count as kept background IP ------------------------

def test_know_how_exclusion_counts_as_reservation():
    text = ("All Work Product, but excluding Vendor's general know-how and independently developed processes, "
            "is the sole and exclusive property of Buyer, and Vendor assigns to Buyer all right, title and interest in it.")
    r = level("IP Ownership Assignment", text)
    assert r.facts["mentions_existing_ip"] is True
    assert r.level == "Medium"


def test_reservation_in_one_span_carries_to_the_others():
    spans = [
        "All Intellectual Property created by Company, including the Deliverables ('Work Product'), but excluding "
        "the Company's general know-how, is the sole and exclusive property of Buyer.",
        "Company hereby assigns and transfers to Buyer all right, title and interest in and to the Work Product.",
    ]
    r = level("IP Ownership Assignment", spans)
    assert (r.level, r.rule_id) == ("Medium", "IP-M1")


def test_assign_everything_with_no_reservation_is_still_high():
    r = level("IP Ownership Assignment", "Company hereby assigns and transfers to Buyer all right, title and interest in the Work Product.")
    assert (r.level, r.rule_id) == ("High", "IP-H2")


# --- Fix 3: CAP-L2 for mutual damages exclusions ------------------------------------------

def test_all_caps_mutual_exclusion_is_low():
    text = ("IN NO EVENT SHALL EITHER PARTY BE LIABLE TO THE OTHER PARTY FOR SPECIAL, INDIRECT, INCIDENTAL OR "
            "CONSEQUENTIAL DAMAGES (INCLUDING LOSS OF PROFITS).")
    r = level("Cap on Liability", text)
    assert (r.level, r.rule_id) == ("Low", "CAP-L2")


def test_mutual_waiver_without_liability_word_is_low():
    text = ("The arbitrator shall not award any Party punitive or consequential damages, and each Party waives "
            "any right to seek such damages.")
    r = level("Cap on Liability", text)
    assert (r.level, r.rule_id) == ("Low", "CAP-L2")


def test_one_sided_exclusion_is_still_medium():
    r = level("Cap on Liability", "In no event shall Supplier be liable for indirect or consequential damages.", ("Customer",))
    assert r.level == "Medium"


def test_exclusion_with_a_cap_figure_is_not_cap_l2():
    text = ("Neither party shall be liable for consequential damages, and neither party's total liability shall exceed "
            "the fees paid in the three (3) months preceding the claim.")
    r = level("Cap on Liability", text)
    assert r.rule_id != "CAP-L2"


# --- Fix 4: COC-L3 catches long 'not an assignment' sentences -----------------------------

def test_long_not_an_assignment_sentence_is_low():
    text = ("No transfer of this Agreement by operation of law or change in Control of a party, including, without "
            "limitation, by merger, consolidation or sale or other transfer of equity interests, shall be considered "
            "an assignment for purposes of this Section 11.9.")
    r = level("Change of Control", text)
    assert (r.level, r.rule_id) == ("Low", "COC-L3")
