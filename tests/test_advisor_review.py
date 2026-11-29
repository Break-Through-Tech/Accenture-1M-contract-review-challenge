import json

import pandas as pd
import pytest

import advisor_review as ar


def make_review(rows):
    frame = pd.DataFrame(rows, columns=["review_id", "category", "spans", "draft_bucket", "advisor_bucket"])
    frame["contract_id"] = frame["review_id"]
    frame["spans_json"] = [json.dumps(s) for s in frame.pop("spans")]
    frame["evidence"] = [" ... ".join(json.loads(s)) for s in frame["spans_json"]]
    frame["draft_note"] = ""
    frame["advisor_note"] = ""
    return frame


TFC_LOW = ["Either party may terminate this Agreement upon ninety (90) days' written notice."]
TFC_HIGH = ["Company may terminate this Agreement at any time upon ten (10) days' notice."]


def test_advisor_label_overrides_draft():
    review = make_review([("R1", "Termination for Convenience", TFC_LOW, "High", "low")])
    labels = ar.reviewer_labels(review)
    assert labels.loc[0, "reviewer_bucket"] == "Low"
    assert labels.loc[0, "reviewer_source"] == "advisor"


def test_draft_used_when_advisor_blank():
    review = make_review([("R1", "Termination for Convenience", TFC_LOW, "Medium", "")])
    assert ar.reviewer_labels(review).loc[0, "reviewer_source"] == "team draft"


def test_bad_reviewer_label_is_rejected():
    review = make_review([("R1", "Termination for Convenience", TFC_LOW, "Severe", "")])
    with pytest.raises(ValueError):
        ar.reviewer_labels(review)


def test_compare_counts_agreement_and_direction():
    review = make_review([
        ("R1", "Termination for Convenience", TFC_LOW, "Low", ""),      # agree
        ("R2", "Termination for Convenience", TFC_HIGH, "Medium", ""),  # rule higher
        ("R3", "Termination for Convenience", TFC_LOW, "", "High"),     # rule lower by two
    ])
    summary = ar.compare(review)["summary"]
    assert summary["n_reviewed"] == 3
    assert summary["bucket_agreement"] == pytest.approx(1 / 3, abs=1e-3)
    assert summary["rule_higher_than_reviewer"] == 1
    assert summary["rule_lower_than_reviewer"] == 1
    assert summary["off_by_two_buckets"] == 1


def test_unlabelled_rows_are_skipped():
    review = make_review([
        ("R1", "Termination for Convenience", TFC_LOW, "Low", ""),
        ("R2", "Termination for Convenience", TFC_HIGH, "", ""),
    ])
    assert ar.compare(review)["summary"]["n_reviewed"] == 1


@pytest.mark.slow
def test_committed_review_set_is_complete():
    review = pd.read_csv(ar.REVIEW_SET, dtype=str).fillna("")
    assert len(review) == 36
    assert review["review_id"].is_unique
    assert review.groupby("category").size().eq(6).all()
    assert set(review["draft_bucket"]) <= {"Low", "Medium", "High"}
