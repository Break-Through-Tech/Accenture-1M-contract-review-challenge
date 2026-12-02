import json

import pandas as pd
import pytest

import risk_validation as rv

TFC = "Termination for Convenience"
TFC_45_MUTUAL = ["Either party may terminate this Agreement upon forty-five (45) days' written notice."]
TFC_90_MUTUAL = ["Either party may terminate this Agreement upon ninety (90) days' written notice."]
TFC_10_ONE_SIDED = ["Company may terminate this Agreement at any time upon ten (10) days' notice."]


def write_review(path, rows):
    frame = pd.DataFrame(rows, columns=["review_id", "category", "spans", "advisor_bucket"])
    frame["contract_id"] = frame["review_id"]
    frame["spans_json"] = [json.dumps(s) for s in frame.pop("spans")]
    frame["evidence"] = [" ... ".join(json.loads(s)) for s in frame["spans_json"]]
    frame["draft_bucket"] = frame["draft_note"] = frame["advisor_note"] = ""
    frame.to_csv(path, index=False)


def write_holdout(path, rows):
    frame = pd.DataFrame(rows, columns=["review_id", "category", "spans", "label_bucket"])
    frame["contract_id"] = frame["review_id"]
    frame["spans_json"] = [json.dumps(s) for s in frame.pop("spans")]
    frame["label_note"] = ""
    frame.to_csv(path, index=False)


@pytest.fixture(autouse=True)
def no_draft_file(monkeypatch, tmp_path):
    # attach_drafts reads the committed draft labels; without the file it blanks the
    # draft column, so the test rows carry their labels in advisor_bucket instead.
    monkeypatch.setattr("advisor_review.DRAFT_LABELS", tmp_path / "missing.csv")


def test_agreement_metrics_perfect_and_shifted():
    labels = pd.Series(["Low", "Medium", "High", "Medium"])
    perfect = rv.agreement_metrics(labels, labels)
    assert perfect["agreement"] == 1.0
    assert perfect["spearman"] == pytest.approx(1.0)
    assert perfect["weighted_kappa"] == pytest.approx(1.0)
    assert perfect["agreement_low"] <= 1.0 <= perfect["agreement_high"]

    shifted = rv.agreement_metrics(labels, pd.Series(["Medium", "High", "High", "High"]))
    assert shifted["agreement"] == 0.25
    assert shifted["rule_higher"] == 3 and shifted["rule_lower"] == 0


def test_unlabelled_holdout_is_skipped_and_bad_labels_rejected(tmp_path):
    review, holdout = tmp_path / "review.csv", tmp_path / "holdout.csv"
    write_review(review, [("R1", TFC, TFC_90_MUTUAL, "Low")])
    write_holdout(holdout, [("H1", TFC, TFC_10_ONE_SIDED, "")])
    assert set(rv.load_labelled_sets(review, holdout)) == {"original"}

    write_holdout(holdout, [("H1", TFC, TFC_10_ONE_SIDED, "high")])
    sets = rv.load_labelled_sets(review, holdout)
    assert sets["holdout"].loc[0, "label"] == "High"

    write_holdout(holdout, [("H1", TFC, TFC_10_ONE_SIDED, "Severe")])
    with pytest.raises(ValueError):
        rv.load_labelled_sets(review, holdout)


def test_score_sets_scores_both_rule_versions(tmp_path):
    review = tmp_path / "review.csv"
    write_review(review, [("R1", TFC, TFC_90_MUTUAL, "Low"), ("R2", TFC, TFC_10_ONE_SIDED, "High")])
    clauses = rv.score_sets(rv.load_labelled_sets(review, tmp_path / "none.csv"))
    assert clauses["v1_bucket"].tolist() == ["Low", "High"]
    assert clauses["current_bucket"].tolist() == ["Low", "High"]
    overall, per_category, _ = rv.summarise(clauses)
    assert set(overall["rules"]) == set(rv.RULE_VERSIONS)
    assert (overall["agreement"] == 1.0).all()
    assert (per_category.loc[per_category["category"] == TFC, "n"] == 2).all()


def test_sample_skips_original_clauses_and_hides_rule_levels(monkeypatch):
    pool = pd.DataFrame({
        "contract_id": [f"C{i}" for i in range(10)],
        "category": TFC,
        "spans": [TFC_90_MUTUAL, TFC_10_ONE_SIDED, TFC_45_MUTUAL] * 3 + [TFC_90_MUTUAL],
    })
    monkeypatch.setattr(rv, "load_spans", lambda split: pool)
    review = pd.DataFrame({"contract_id": ["C0", "C1"], "category": [TFC, TFC]})
    holdout = rv.sample(review)

    assert not {"C0", "C1"} & set(holdout["contract_id"])
    assert len(holdout) == rv.PER_CATEGORY
    assert not [c for c in holdout.columns if "level" in c or "rule" in c]
    assert (holdout["label_bucket"] == "").all()


def test_notice_sensitivity_counts_clauses_that_move(monkeypatch, tmp_path):
    pool = pd.DataFrame({"contract_id": ["C1", "C2"], "category": TFC,
                         "spans": [TFC_45_MUTUAL, TFC_90_MUTUAL]})
    monkeypatch.setattr(rv, "load_spans", lambda split: pool)
    review = tmp_path / "review.csv"
    write_review(review, [("R1", TFC, TFC_45_MUTUAL, "Low")])
    sets = rv.load_labelled_sets(review, tmp_path / "none.csv")
    table = rv.notice_sensitivity(rv.score_sets(sets), sets).set_index(["rules", "notice_days"])

    # 45 days is short at the chosen 60, but safe once the threshold drops to 30.
    assert table.loc[("current", 30), "val_moved_vs_chosen"] == 1
    assert table.loc[("current", 60), "val_moved_vs_chosen"] == 0
    assert table.loc[("current", 30), "original_agreement"] == 1.0
    assert table.loc[("current", 60), "original_agreement"] == 0.0
