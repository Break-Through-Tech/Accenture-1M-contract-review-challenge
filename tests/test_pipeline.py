"""End-to-end pipeline: preprocess -> chunk -> classify -> evidence -> risk -> contract score.

The trained BERT is not in the repo (models/ is gitignored), so these tests drive every
stage with a word tokenizer and a keyword "classifier" that flags a category when its
trigger word is in the chunk. Everything after the model is the real code.
"""

import json
import re

import numpy as np
import pandas as pd
import pytest

pytest.importorskip("torch")

from contract_triage import triage  # noqa: E402
from pipeline import (EVIDENCE_CUES, MIN_SEGMENT_CHARS, detect, extract_evidence, find_evidence,  # noqa: E402
                      read_text_files, run_pipeline, segments, to_json, write_outputs)


class WordTokenizer:
    """One token per run of non-space characters, with exact character offsets."""

    def __init__(self):
        self.vocab: dict[str, int] = {}

    def __call__(self, text, add_special_tokens=False, return_offsets_mapping=True):
        words = list(re.finditer(r"\S+", text))
        ids = [self.vocab.setdefault(w.group(0).lower(), len(self.vocab) + 1000) for w in words]
        return {"input_ids": ids, "offset_mapping": [w.span() for w in words]}


class KeywordClassifier:
    """Probability 0.9 for a category when its trigger word is in the chunk, else 0.01."""

    TRIGGERS = {"Anti-Assignment": "assign", "Termination for Convenience": "terminate",
                "Governing Law": "governed"}

    def __init__(self):
        self.tokenizer = WordTokenizer()
        self.categories = list(self.TRIGGERS)
        self.thresholds = np.array([0.5, 0.5, 0.5])

    def predict(self, ids):
        out = np.full((len(ids), len(self.categories)), 0.01, dtype=np.float32)
        for j, word in enumerate(self.TRIGGERS.values()):
            hit = {i for w, i in self.tokenizer.vocab.items() if w.startswith(word)}
            for row, chunk_ids in enumerate(ids):
                if hit & set(chunk_ids):
                    out[row, j] = 0.9
        return out


RISKY = (
    "MASTER  SERVICES AGREEMENT\n\n\n\n"
    "Page 1 of 2\n"
    "1. Assignment.\n"
    "Customer may not assign this Agreement without the prior written consent of Supplier, "
    "which Supplier may withhold in its sole discretion.\n\n"
    "2. Termination.\n"
    "Supplier may terminate this Agreement at any time for convenience upon ten (10) days "
    "prior written notice to Customer.\n\n"
    "3. This Agreement is governed by the laws of New York."
)
QUIET = "LETTER OF INTENT\n\nThe parties will meet next week to discuss a possible arrangement."


def contracts():
    return pd.DataFrame({"contract_id": ["risky", "quiet"], "text": [RISKY, QUIET]})


# --- stages ---------------------------------------------------------------------------

def test_segments_split_sentences_and_lines_with_exact_offsets():
    text = "Heading\nFirst sentence here. Second one; Third part; and fourth.\n\n  Indented line.  "
    spans = segments(text)
    # a semicolon before a lower-case word stays inside the sentence (list items)
    assert [text[s:e] for s, e in spans] == [
        "Heading", "First sentence here.", "Second one;", "Third part; and fourth.", "Indented line."]


def test_segments_cut_run_on_text():
    text = "x" * 3500
    assert [e - s for s, e in segments(text)] == [1500, 1500, 500]


def test_find_evidence_prefers_clause_sentences_over_headings_and_breach():
    text = ("TERM AND TERMINATION\n"
            "Either party may terminate this Agreement upon breach if the breach is not cured in 30 days.\n"
            "Either party may terminate this Agreement for convenience on sixty (60) days written notice.")
    ev = find_evidence(text, "Termination for Convenience", [(0, len(text), 0.9, 0)])
    assert [r["text"] for r in ev] == [
        "Either party may terminate this Agreement for convenience on sixty (60) days written notice."]
    assert all(text[r["start"]:r["end"]] == r["text"] for r in ev)
    assert len("TERM AND TERMINATION") < MIN_SEGMENT_CHARS


def test_find_evidence_ignores_non_exclusive_grants():
    text = ("Licensor grants Licensee a non-exclusive, worldwide license to use the Software.\n"
            "During the Term, Distributor shall not sell any competing product in the Territory.")
    ev = find_evidence(text, "Exclusivity", [(0, len(text), 0.8, 0)])
    assert [r["text"] for r in ev] == [
        "During the Term, Distributor shall not sell any competing product in the Territory."]


def test_find_evidence_skips_numbered_headings():
    text = ("APPOINTMENT 2.1 Exclusivity and Territory.\n"
            "Supplier appoints Distributor as its exclusive distributor of the Products in the Territory.")
    ev = find_evidence(text, "Exclusivity", [(0, len(text), 0.9, 0)])
    assert [r["text"][:20] for r in ev] == ["Supplier appoints Di"]


def test_find_evidence_only_reads_inside_the_flagged_chunk():
    text = "Supplier may terminate for convenience on ten days notice to the Customer.\n" + "filler " * 50
    start = text.index("filler")
    assert find_evidence(text, "Termination for Convenience", [(start, len(text), 0.9, 1)]) == []


def test_every_rule_category_has_evidence_cues():
    from risk_rules import RULES
    assert set(EVIDENCE_CUES) == set(RULES)


def test_detect_uses_per_category_thresholds_and_keeps_best_chunk():
    chunks = pd.DataFrame({"contract_id": ["a", "a", "b"], "chunk_index": [0, 1, 0],
                           "start": [0, 100, 0], "end": [120, 200, 50]})
    probs = np.array([[0.6, 0.2], [0.8, 0.9], [0.4, 0.95]])
    det = detect(chunks, probs, ["Anti-Assignment", "Parties"], np.array([0.5, 0.92]))
    rows = {(r.contract_id, r.category): r for r in det.itertuples()}
    assert set(rows) == {("a", "Anti-Assignment"), ("b", "Parties")}
    assert rows[("a", "Anti-Assignment")].chunk_indices == [0, 1]
    assert rows[("a", "Anti-Assignment")].best_chunk_start == 100
    assert rows[("a", "Anti-Assignment")].has_risk_rule and not rows[("b", "Parties")].has_risk_rule


def test_detect_and_evidence_ignore_the_chunk_frame_index():
    """A filtered chunks frame keeps its old index labels; rows must still line up with probs."""
    text = "Customer may not assign this Agreement without the prior written consent of Supplier."
    contracts_ = pd.DataFrame({"contract_id": ["a"], "text": [text]})
    chunks = pd.DataFrame({"contract_id": ["a", "a"], "chunk_index": [0, 1], "start": [0, 40],
                           "end": [40, len(text)]}, index=[10, 11])
    probs = np.array([[0.1], [0.9]])
    det = detect(chunks, probs, ["Anti-Assignment"], np.array([0.5]))
    assert det["chunk_indices"].tolist() == [[1]] and det["best_chunk_start"].tolist() == [40]
    ev = extract_evidence(contracts_, chunks, probs, ["Anti-Assignment"], det)
    assert ev["text"].tolist() == [text] and ev["chunk_index"].tolist() == [1]


def test_read_text_files_refuses_other_formats_and_clashing_names(tmp_path):
    (tmp_path / "deal.pdf").write_bytes(b"%PDF-1.4 binary")
    with pytest.raises(ValueError, match="not a .txt file"):
        read_text_files([tmp_path / "deal.pdf"])
    for folder in ("one", "two"):
        (tmp_path / folder).mkdir()
        (tmp_path / folder / "deal.txt").write_text("text", encoding="utf-8")
    with pytest.raises(ValueError, match="share a name"):
        read_text_files([tmp_path / "one", tmp_path / "two"])
    assert read_text_files([tmp_path / "one"])["contract_id"].tolist() == ["deal"]


def test_triage_keeps_contracts_with_nothing_detected():
    clauses = pd.DataFrame([("a", "Cap on Liability", "High")], columns=["contract_id", "category", "level"])
    out = triage(clauses, contract_ids=["a", "empty"]).set_index("contract_id")
    assert out.loc["empty", "priority"] == "Needs human read"
    assert out.loc["empty", "score"] == 0 and out.loc["empty", "n_not_detected"] == 6
    assert list(triage(clauses)["contract_id"]) == ["a"]  # default unchanged


# --- whole run ------------------------------------------------------------------------

def test_pipeline_runs_end_to_end():
    result = run_pipeline(contracts(), KeywordClassifier(), reviewer_aliases=("Customer",))

    cleaned = result.contracts.set_index("contract_id")["text"]
    assert "Page 1 of 2" not in cleaned["risky"] and "MASTER SERVICES" in cleaned["risky"]

    assert set(result.detections["category"]) == set(KeywordClassifier.TRIGGERS)
    risk = result.clause_risk.set_index("category")
    assert set(risk.index) == {"Anti-Assignment", "Termination for Convenience"}  # Governing Law has no rule
    assert risk.loc["Anti-Assignment", "level"] == "High"  # sole discretion, against the Customer
    assert risk.loc["Termination for Convenience", "level"] == "High"  # only Supplier, 10 days
    for r in result.clause_risk.itertuples():
        assert cleaned[r.contract_id][r.evidence_start:r.evidence_end].strip() == r.evidence

    scores = result.contract_scores.set_index("contract_id")
    assert list(result.contract_scores["contract_id"]) == ["risky", "quiet"]
    assert scores.loc["risky", "priority"] == "High" and scores.loc["risky", "score"] > 0
    assert scores.loc["quiet", "priority"] == "Needs human read" and scores.loc["quiet", "score"] == 0


def test_long_contract_is_chunked_and_evidence_found_past_the_first_window():
    text = "Recitals and definitions go here. " * 300 + (
        "\nCustomer may not assign this Agreement without the prior written consent of Supplier.")
    result = run_pipeline(pd.DataFrame({"contract_id": ["long"], "text": [text]}), KeywordClassifier())
    assert len(result.chunks) > 2
    ev = result.evidence.iloc[0]
    assert ev["chunk_index"] == result.chunks["chunk_index"].max()
    assert ev["text"].startswith("Customer may not assign")


def test_outputs_are_written(tmp_path):
    result = run_pipeline(contracts(), KeywordClassifier())
    write_outputs(result, tmp_path, title="test")
    for name in ("contract_scores.csv", "clause_risk.csv", "evidence.csv", "detections.csv",
                 "chunk_predictions.csv", "pipeline_output.json", "REPORT.md"):
        assert (tmp_path / name).stat().st_size > 0
    records = json.loads((tmp_path / "pipeline_output.json").read_text(encoding="utf-8"))
    assert [r["contract_id"] for r in records] == ["risky", "quiet"]
    assert {c["category"] for c in records[0]["clauses"]} == {"Anti-Assignment", "Termination for Convenience"}
    assert records[0]["other_detected_categories"][0]["category"] == "Governing Law"
    assert "Cap on Liability" in records[0]["not_detected"]
    assert to_json(result) == records
    report = (tmp_path / "REPORT.md").read_text(encoding="utf-8")
    assert report.startswith("# Contract review pipeline: test") and "### 1. risky" in report
