"""End-to-end contract review pipeline
One call takes raw contract text to a ranked review queue:

    raw text
      -> 1. preprocess   clean_text.clean_with_map: whitespace, page markers, dot leaders
      -> 2. chunk        the baseline's 512-token, 64-overlap windows (same as training)
      -> 3. classify     fine-tuned BERT (models/transformer_v1), one probability per category
                         per chunk; a category is detected when any chunk passes its
                         validation-tuned threshold
      -> 4. evidence     the sentences inside the flagged chunks that carry the category's
                         cue words, with character offsets into the cleaned text
      -> 5. risk         risk_rules.score_clause on that evidence: Low / Medium / High,
                         rule id and rationale, for the six categories that have rules
      -> 6. score        contract_triage: 0-100 contract score and review priority

Run from the project folder::

    python scripts/pipeline.py --input path/to/contract.txt          # one or more .txt files or folders
    python scripts/pipeline.py --split val                          # the validation contracts
    python scripts/pipeline.py --input deal.txt --reviewer-alias Customer --reviewer-alias "Acme Corp"

Writes to ``results/pipeline/<name>/``: contract_scores.csv, clause_risk.csv, evidence.csv,
detections.csv, chunk_predictions.csv, pipeline_output.json and REPORT.md. The test split
is never read unless asked for with ``--split test``.

Why the evidence step exists: the classifier works on ~2,000-character chunks, but the risk
rules are regular expressions written for a clause-length span. Run over a whole chunk,
a "terminate" in a neighbouring sentence can decide the Termination for Convenience level.
So each flagged chunk is cut into sentences, and only the sentences with the category's cue
words go to the rules. When none do, the category stays detected but scores Medium under
``EVIDENCE.none`` (Low needs positive evidence, as in RISK_DESIGN.md).
"""
from __future__ import annotations

import argparse
import json
import re
from dataclasses import dataclass, field
from pathlib import Path
from typing import Protocol, Sequence

import numpy as np
import pandas as pd

from clean_text import clean_with_map
from contract_triage import WEIGHTS, report as triage_report, triage
from risk_rules import DEFAULT_CONFIG, RULES, RiskResult, RuleConfig, score_clause

PROJECT_DIR = Path(__file__).resolve().parents[1]
PROCESSED_DIR = PROJECT_DIR / "data" / "processed"
MODEL_DIR = PROJECT_DIR / "models" / "transformer_v1"
OUTPUT_DIR = PROJECT_DIR / "results" / "pipeline"

MAX_EVIDENCE_SPANS = 3  # sentences per category passed to the rules
MAX_SEGMENT_CHARS = 1500  # a "sentence" longer than this is cut, so one run-on cannot swamp a rule
MIN_SEGMENT_CHARS = 40  # shorter lines are headings ("TERM AND TERMINATION"), not clauses
HEADING_MAX_WORDS = 8  # up to this many words and no verb: a heading ("2.1 Exclusivity and Territory.")
_VERB_RE = re.compile(r"\b(?:shall|may|will|must|agrees?|is|are|be|has|have|grants?|hereby|can|cannot)\b", re.I)
EVIDENCE_PREVIEW_CHARS = 300


# --- 1. preprocess -------------------------------------------------------------------

def preprocess(contracts: pd.DataFrame) -> pd.DataFrame:
    """Clean each contract's text. Expects ``contract_id`` and ``text`` columns.

    Cleaning is idempotent, so contracts already in data/processed come out unchanged and
    their annotation offsets still line up with the text.
    """
    out = contracts[["contract_id", "text"]].copy()
    cleaned = [clean_with_map(t)[0] for t in out["text"]]
    out["n_chars_removed"] = [len(raw) - len(c) for raw, c in zip(out["text"], cleaned)]
    out["text"] = cleaned
    return out.reset_index(drop=True)


# --- 2. chunk ------------------------------------------------------------------------

def chunk(contracts: pd.DataFrame, tokenizer) -> tuple[pd.DataFrame, list[list[int]]]:
    """Baseline windows and the token ids BERT sees, exactly as at training time."""
    from train_transformer import make_examples

    chunks, ids = make_examples(contracts.assign(split="input"), tokenizer)
    return chunks.drop(columns="split"), ids


# --- 3. classify ---------------------------------------------------------------------

class Classifier(Protocol):
    tokenizer: object
    categories: list[str]
    thresholds: np.ndarray  # one per category, same order

    def predict(self, ids: Sequence[list[int]]) -> np.ndarray: ...  # (chunks, categories)


class TransformerClassifier:
    """The fine-tuned BERT saved by train_transformer.py, with its per-category thresholds."""

    def __init__(self, model_dir: Path = MODEL_DIR, batch_size: int = 16, device: str | None = None):
        import torch
        from transformers import AutoModelForSequenceClassification, AutoTokenizer

        from train_transformer import pick_device

        model_dir = Path(model_dir)
        if not (model_dir / "model.safetensors").exists():
            raise FileNotFoundError(
                f"No trained model in {model_dir}. Train one with 'python scripts/train_transformer.py' "
                "or copy models/transformer_v1 from the team drive.")
        self.device = torch.device(device) if device else pick_device()
        self.batch_size = batch_size
        self.tokenizer = AutoTokenizer.from_pretrained(model_dir)
        self.tokenizer.model_max_length = 10**9  # whole contracts are tokenized, then windowed
        self.model = AutoModelForSequenceClassification.from_pretrained(model_dir).to(self.device).eval()
        id2label = self.model.config.id2label
        self.categories = [id2label[i] for i in range(len(id2label))]
        saved = json.loads((model_dir / "thresholds.json").read_text(encoding="utf-8"))
        self.thresholds = np.array([saved[c] for c in self.categories], dtype=float)

    def predict(self, ids: Sequence[list[int]]) -> np.ndarray:
        import torch

        from train_transformer import collate

        tok = self.tokenizer
        out = []
        with torch.no_grad():
            for i in range(0, len(ids), self.batch_size):
                batch = [(x, np.zeros(0, dtype=np.float32)) for x in ids[i:i + self.batch_size]]
                enc = collate(batch, tok.cls_token_id, tok.sep_token_id, tok.pad_token_id)
                logits = self.model(input_ids=enc["input_ids"].to(self.device),
                                    attention_mask=enc["attention_mask"].to(self.device)).logits
                out.append(torch.sigmoid(logits).float().cpu().numpy())
        return np.concatenate(out) if out else np.zeros((0, len(self.categories)), dtype=np.float32)


def detect(chunks: pd.DataFrame, probs: np.ndarray, categories: list[str],
           thresholds: np.ndarray) -> pd.DataFrame:
    """One row per contract and detected category.

    A category is detected in a contract when any chunk passes its threshold, which is how
    the transformer's contract-level metrics were computed. Row ``i`` of ``chunks`` must be
    row ``i`` of ``probs``; the frame's own index labels are ignored.
    """
    probs = np.asarray(probs, dtype=float)
    flagged = np.asarray(probs >= np.asarray(thresholds, dtype=float))
    contract_ids = chunks["contract_id"].to_numpy()
    chunk_index = chunks["chunk_index"].to_numpy(dtype=int)
    starts = chunks["start"].to_numpy(dtype=int)
    ends = chunks["end"].to_numpy(dtype=int)
    rows = []
    for cid in pd.unique(contract_ids):  # first-appearance order
        idx = np.flatnonzero(contract_ids == cid)
        for j in np.flatnonzero(flagged[idx].any(axis=0)):
            hits = idx[flagged[idx, j]]
            best = int(hits[np.argmax(probs[hits, j])])
            rows.append({
                "contract_id": cid,
                "category": categories[j],
                "probability": round(float(probs[best, j]), 4),
                "threshold": round(float(thresholds[j]), 4),
                "n_chunks": len(hits),
                "chunk_indices": [int(i) for i in chunk_index[hits]],
                "best_chunk_start": int(starts[best]),
                "best_chunk_end": int(ends[best]),
                "has_risk_rule": categories[j] in RULES,
            })
    return pd.DataFrame(rows, columns=["contract_id", "category", "probability", "threshold", "n_chunks",
                                       "chunk_indices", "best_chunk_start", "best_chunk_end", "has_risk_rule"])


# --- 4. evidence ---------------------------------------------------------------------

# A sentence is evidence for a category when it matches ``must``; each distinct ``boost`` cue
# adds a point and an ``against`` match takes one away. The words come from the risk-factor
# table and the rules' own patterns.
_TERMINATE = r"terminat\w*|cancel\w*"
EVIDENCE_CUES: dict[str, dict[str, re.Pattern]] = {
    "Cap on Liability": {
        "must": re.compile(r"\bliab\w*|\bdamages\b", re.I),
        "boost": re.compile(r"in\s+no\s+event|exceed|aggregate|limit\w*|maximum|cap\b|"
                            r"fees?\s+paid|amounts?\s+paid|consequential|indirect", re.I),
    },
    "Termination for Convenience": {
        "must": re.compile(_TERMINATE, re.I),
        "boost": re.compile(r"convenience|without\s+cause|for\s+any\s+reason|for\s+any\s+or\s+no|"
                            r"any\s+time|at\s+will|sole\s+discretion|"
                            r"(?:days?|months?)'?\s*(?:\(\d+\)\s*)?(?:prior\s+)?(?:written\s+)?notice", re.I),
        # termination for breach or insolvency is a different clause
        "against": re.compile(r"breach|default|insolven|bankrupt|cure\b|fail(?:s|ure)?\s+to", re.I),
    },
    "Change of Control": {
        "must": re.compile(r"change\s+(?:of|in)\s+(?:the\s+)?control|controlling\s+interest|"
                           r"\bmerge[rds]?\b|acqui(?:re|sition)|substantially\s+all|"
                           r"voting\s+(?:power|securities|stock|control)|beneficial\s+own", re.I),
        "boost": re.compile(rf"{_TERMINATE}|consent|notice|notif|assign\w*|deemed", re.I),
    },
    "Anti-Assignment": {
        "must": re.compile(r"\bassign\w*|\btransfer\w*|\bdelegat\w*", re.I),
        "boost": re.compile(r"consent|prior\s+written|without\s+the|not\s+be|may\s+not|shall\s+not|"
                            r"void|prohibit|unreasonabl|affiliate|successor", re.I),
    },
    "Exclusivity": {
        "must": re.compile(r"(?<!non-)(?<!non)(?<!non )exclusiv\w*|"
                           r"\bsole\s+(?:and\s+exclusive\s+)?(?:provider|source|supplier|distributor|vendor|licensee)|"
                           r"\b(?:shall|will|agrees?|may)\s+not\b.{0,100}?\b(?:compet\w*|purchase|sell|engag\w*|"
                           r"distribut\w*|appoint|provide|enter\s+into|exploit|endorse|represent)", re.I),
        "boost": re.compile(r"territory|worldwide|appoint|minimum|during\s+the\s+term|purchase|compet\w*|"
                            r"any\s+other|third\s+part\w*|another", re.I),
        # a non-exclusive licence grant is the opposite of an exclusivity clause
        "against": re.compile(r"non-?\s?exclusive", re.I),
    },
    "IP Ownership Assignment": {
        "must": re.compile(r"intellectual\s+property|invention|work\s+product|deliverable|copyright|"
                           r"patent|improvement|know-how|developments?\b|work\s+made\s+for\s+hire", re.I),
        "boost": re.compile(r"\bown\w*|assign\w*|\bvest\w*|title|property\s+of|right,\s+title|"
                            r"made\s+for\s+hire", re.I),
    },
}

# Sentence ends: a period or semicolon followed by space and something that starts a
# sentence, or a line break. Abbreviations ("Inc. and") are not followed by a capital
# often enough to matter for picking evidence.
_SENTENCE_END = re.compile(r"(?<=[.;])\s+(?=[\"'(\[A-Z0-9])|\n+")


def segments(text: str, start: int = 0, end: int | None = None) -> list[tuple[int, int]]:
    """``(start, end)`` character spans of the sentences in ``text[start:end]``.

    Spans are trimmed of surrounding whitespace and cut at ``MAX_SEGMENT_CHARS``.
    """
    end = len(text) if end is None else end
    bounds, pos = [], start
    for match in _SENTENCE_END.finditer(text, start, end):
        bounds.append((pos, match.start()))
        pos = match.end()
    bounds.append((pos, end))
    out = []
    for s, e in bounds:
        while s < e and text[s].isspace():
            s += 1
        while e > s and text[e - 1].isspace():
            e -= 1
        for cut in range(s, e, MAX_SEGMENT_CHARS):
            out.append((cut, min(cut + MAX_SEGMENT_CHARS, e)))
    return out


def _is_heading(sentence: str) -> bool:
    return len(sentence.split()) <= HEADING_MAX_WORDS and not _VERB_RE.search(sentence)


def _paragraph_bounds(text: str, start: int, end: int) -> tuple[int, int]:
    """Widen ``[start, end)`` to whole lines, so chunk edges do not cut a sentence in half."""
    s = text.rfind("\n", 0, start) + 1
    e = text.find("\n", end)
    return s, len(text) if e < 0 else e


def find_evidence(text: str, category: str, chunk_spans: Sequence[tuple[int, int, float, int]],
                  max_spans: int = MAX_EVIDENCE_SPANS) -> list[dict]:
    """The sentences in the flagged chunks that most look like ``category``'s clause.

    ``chunk_spans`` holds ``(start, end, probability, chunk_index)`` for each flagged chunk.
    Candidates are sentences of at least ``MIN_SEGMENT_CHARS``, other than headings, that
    match the category's ``must`` cue. They are ranked by cue score (distinct ``boost`` cues, minus one for an
    ``against`` match), then by the chunk's probability, then by position. When any candidate
    scores above zero, the zero-score ones are dropped: the rules take the riskiest span, so a
    weak extra sentence can only add noise. Sentences in the 64-token overlap of two chunks are
    counted once, under the more confident chunk. Returns up to ``max_spans`` rows in reading
    order; an empty list means no sentence fits.
    """
    cues = EVIDENCE_CUES[category]
    found: dict[tuple[int, int], dict] = {}
    for c_start, c_end, prob, c_index in chunk_spans:
        p_start, p_end = _paragraph_bounds(text, c_start, c_end)
        for s, e in segments(text, p_start, p_end):
            if e <= c_start or s >= c_end:  # outside the chunk the model actually saw
                continue
            sentence = text[s:e]
            if e - s < MIN_SEGMENT_CHARS or not cues["must"].search(sentence) or _is_heading(sentence):
                continue
            boost = len({m.group(0).lower() for m in cues["boost"].finditer(sentence)})
            if "against" in cues and cues["against"].search(sentence):
                boost -= 1
            if (s, e) not in found or prob > found[(s, e)]["chunk_probability"]:
                found[(s, e)] = {"start": s, "end": e, "text": sentence, "cue_score": boost,
                                 "chunk_index": c_index, "chunk_probability": round(float(prob), 4)}
    ranked = sorted(found.values(), key=lambda r: (-r["cue_score"], -r["chunk_probability"], r["start"]))
    if ranked and ranked[0]["cue_score"] > 0:
        ranked = [r for r in ranked if r["cue_score"] > 0]
    return sorted(ranked[:max_spans], key=lambda r: r["start"])


def extract_evidence(contracts: pd.DataFrame, chunks: pd.DataFrame, probs: np.ndarray,
                     categories: list[str], detections: pd.DataFrame) -> pd.DataFrame:
    """Evidence sentences for every detected category that has a risk rule.

    Row ``i`` of ``chunks`` must be row ``i`` of ``probs``; the frame's index labels are ignored.
    """
    probs = np.asarray(probs, dtype=float)
    texts = dict(zip(contracts["contract_id"], contracts["text"]))
    col = {c: j for j, c in enumerate(categories)}
    contract_ids = chunks["contract_id"].to_numpy()
    chunk_index = chunks["chunk_index"].to_numpy(dtype=int)
    starts = chunks["start"].to_numpy(dtype=int)
    ends = chunks["end"].to_numpy(dtype=int)
    rows = []
    for det in detections[detections["has_risk_rule"]].to_dict("records"):
        cid, category = det["contract_id"], str(det["category"])
        wanted = {int(i) for i in det["chunk_indices"]}
        flagged = [int(i) for i in np.flatnonzero(contract_ids == cid) if chunk_index[i] in wanted]
        spans = [(int(starts[i]), int(ends[i]), float(probs[i, col[category]]), int(chunk_index[i]))
                 for i in flagged]
        for rank, ev in enumerate(find_evidence(texts[cid], category, spans), start=1):
            rows.append({"contract_id": cid, "category": category, "rank": rank, **ev})
    return pd.DataFrame(rows, columns=["contract_id", "category", "rank", "start", "end", "text",
                                       "cue_score", "chunk_index", "chunk_probability"])


# --- 5. risk -------------------------------------------------------------------------

NO_EVIDENCE = RiskResult(
    category="",
    level="Medium",
    rule_id="EVIDENCE.none",
    rationale=("The classifier found this clause, but no sentence in the flagged text has the words "
               "the rules read, so it cannot be rated; Medium until someone reads the passage."),
)


def score_risk(detections: pd.DataFrame, evidence: pd.DataFrame, reviewer_aliases: Sequence[str] = (),
               config: RuleConfig = DEFAULT_CONFIG) -> pd.DataFrame:
    """One row per contract and detected rule category, with the level and its evidence."""
    grouped = {k: g for k, g in evidence.groupby(["contract_id", "category"], sort=False)}
    rows = []
    for det in detections[detections["has_risk_rule"]].to_dict("records"):
        cid, category = det["contract_id"], str(det["category"])
        ev = grouped.get((cid, category))
        if ev is None or ev.empty:
            result = NO_EVIDENCE
            start, end = int(det["best_chunk_start"]), int(det["best_chunk_end"])
        else:
            spans = ev.to_dict("records")
            texts = [str(s["text"]).strip() for s in spans]
            result = score_clause(category, texts, reviewer_aliases, config)
            hit = spans[texts.index(result.evidence)] if result.evidence in texts else spans[0]
            start, end = int(hit["start"]), int(hit["end"])
        rows.append({
            "contract_id": cid,
            "category": category,
            "probability": det["probability"],
            "level": result.level,
            "rule_id": result.rule_id,
            "rationale": result.rationale,
            "assumptions": " ".join(result.assumptions),
            "span_levels": ",".join(result.span_levels),
            "facts": json.dumps(result.facts, sort_keys=True),
            "evidence_start": start,
            "evidence_end": end,
            "evidence": result.evidence,
        })
    return pd.DataFrame(rows, columns=["contract_id", "category", "probability", "level", "rule_id", "rationale",
                                       "assumptions", "span_levels", "facts", "evidence_start", "evidence_end",
                                       "evidence"])


# --- 6. contract score ----------------------------------------------------------------

def score_contracts(clause_risk: pd.DataFrame, contract_ids: Sequence[str]) -> pd.DataFrame:
    """Contract score and priority; contracts with no rule category detected are kept."""
    return triage(clause_risk[["contract_id", "category", "level"]], contract_ids=contract_ids)


# --- the whole run -------------------------------------------------------------------

@dataclass
class PipelineResult:
    contracts: pd.DataFrame  # cleaned text
    chunks: pd.DataFrame
    probabilities: np.ndarray  # (chunks, categories)
    categories: list[str]
    detections: pd.DataFrame
    evidence: pd.DataFrame
    clause_risk: pd.DataFrame
    contract_scores: pd.DataFrame
    reviewer_aliases: tuple[str, ...] = field(default_factory=tuple)


def run_pipeline(contracts: pd.DataFrame, classifier: Classifier, reviewer_aliases: Sequence[str] = (),
                 config: RuleConfig = DEFAULT_CONFIG, verbose: bool = False) -> PipelineResult:
    """Run all six stages on ``contracts`` (columns ``contract_id`` and raw ``text``)."""
    if contracts["contract_id"].duplicated().any():
        raise ValueError("contract_id must be unique")

    def log(message: str) -> None:
        if verbose:
            print(message, flush=True)

    cleaned = preprocess(contracts)
    log(f"1 preprocess: {len(cleaned)} contracts, {cleaned['n_chars_removed'].sum():,} characters removed")
    chunks, ids = chunk(cleaned, classifier.tokenizer)
    log(f"2 chunk:      {len(chunks)} chunks")
    probs = classifier.predict(ids)
    detections = detect(chunks, probs, classifier.categories, classifier.thresholds)
    log(f"3 classify:   {len(detections)} contract-category detections "
        f"({int(detections['has_risk_rule'].sum())} with a risk rule)")
    evidence = extract_evidence(cleaned, chunks, probs, classifier.categories, detections)
    log(f"4 evidence:   {len(evidence)} evidence sentences")
    clause_risk = score_risk(detections, evidence, reviewer_aliases, config)
    log(f"5 risk:       {clause_risk['level'].value_counts().to_dict()}")
    scores = score_contracts(clause_risk, cleaned["contract_id"].tolist())
    log(f"6 score:      {scores['priority'].value_counts().to_dict()}")
    return PipelineResult(cleaned, chunks, probs, list(classifier.categories), detections, evidence,
                          clause_risk, scores, tuple(reviewer_aliases))


# --- output --------------------------------------------------------------------------

def to_json(result: PipelineResult) -> list[dict]:
    """One nested record per contract, in review order."""
    risk = {k: g for k, g in result.clause_risk.groupby("contract_id", sort=False)}
    dets = {k: g for k, g in result.detections.groupby("contract_id", sort=False)}
    out = []
    for row in result.contract_scores.to_dict("records"):
        clauses = risk.get(row["contract_id"], result.clause_risk.iloc[0:0]).to_dict("records")
        detected = dets.get(row["contract_id"], result.detections.iloc[0:0]).to_dict("records")
        found = {r["category"] for r in clauses}
        out.append({
            **{str(k): _plain(v) for k, v in row.items()},
            "clauses": [
                {**{k: _plain(r[k]) for k in ("category", "level", "rule_id", "rationale", "assumptions",
                                              "evidence_start", "evidence_end", "evidence")},
                 "probability": float(r["probability"]), "facts": json.loads(str(r["facts"]))}
                for r in clauses
            ],
            "not_detected": [c for c in WEIGHTS if c not in found],
            "other_detected_categories": [
                {"category": r["category"], "probability": float(r["probability"]),
                 "start": int(r["best_chunk_start"]), "end": int(r["best_chunk_end"])}
                for r in detected if not r["has_risk_rule"]
            ],
        })
    return out


def _plain(value):
    """A numpy scalar as the matching Python value, so json.dumps accepts it."""
    return value.item() if isinstance(value, np.generic) else value


def contract_report(result: PipelineResult, title: str, max_contracts: int = 25) -> str:
    """REPORT.md: the triage roll-up followed by the clause-by-clause read of each contract."""
    alias_note = (f"Reviewer: {', '.join(result.reviewer_aliases)}." if result.reviewer_aliases else
                  "No reviewer party given, so one-sided terms are read against the reviewer.")
    head = triage_report(result.contract_scores).split("\n")
    head[0] = f"# Contract review pipeline: {title}"
    head[2] = (f"Contracts run through the pipeline: **{len(result.contract_scores)}**. Input is raw contract text; "
               "clauses are found by the transformer classifier, not by annotators, so classifier misses and "
               f"false alarms are included. {alias_note}")
    limits = head.index("## Limits")
    head = head[:limits] + [
        "- Clause levels come from sentences the evidence step picked inside the flagged chunks; "
        "`EVIDENCE.none` means the classifier flagged a category but no sentence had the rule's cue words.",
    ] + head[limits:]
    head = [h for h in head if not h.startswith("- Uses annotated spans")]
    lines = head + ["", "## Clause detail", ""]
    risk = {k: g for k, g in result.clause_risk.groupby("contract_id", sort=False)}
    for row in result.contract_scores.head(max_contracts).to_dict("records"):
        lines += [f"### {row['rank']}. {row['contract_id']}", "",
                  f"Priority **{row['priority']}**, score {row['score']}.", ""]
        clauses = risk.get(row["contract_id"])
        if clauses is None:
            lines += ["No clause in the six rule categories was detected.", ""]
            continue
        lines += ["| Category | Level | Rule | Why | Evidence |", "|---|---|---|---|---|"]
        for r in clauses.to_dict("records"):
            ev = re.sub(r"\s+", " ", str(r["evidence"]))
            ev = ev[:EVIDENCE_PREVIEW_CHARS] + ("..." if len(ev) > EVIDENCE_PREVIEW_CHARS else "")
            ev = ev.replace("|", "\\|") or f"chars {r['evidence_start']}-{r['evidence_end']}"
            lines.append(f"| {r['category']} | {r['level']} | `{r['rule_id']}` | {r['rationale']} | {ev} |")
        missing = [c for c in WEIGHTS if c not in set(clauses["category"])]
        lines += ["", f"Not detected (Unknown, not Low): {', '.join(missing) or 'none'}.", ""]
    if len(result.contract_scores) > max_contracts:
        lines.append(f"Clause detail for the other {len(result.contract_scores) - max_contracts} contracts "
                     "is in clause_risk.csv.")
    return "\n".join(lines) + "\n"


def write_outputs(result: PipelineResult, output_dir: Path, title: str) -> None:
    output_dir.mkdir(parents=True, exist_ok=True)
    result.contract_scores.to_csv(output_dir / "contract_scores.csv", index=False)
    result.clause_risk.to_csv(output_dir / "clause_risk.csv", index=False)
    result.evidence.to_csv(output_dir / "evidence.csv", index=False)
    result.detections.to_csv(output_dir / "detections.csv", index=False)
    probs = pd.DataFrame(result.probabilities, columns=result.categories).round(4).add_prefix("prob__")
    pd.concat([result.chunks.reset_index(drop=True), probs], axis=1).to_csv(
        output_dir / "chunk_predictions.csv", index=False)
    (output_dir / "pipeline_output.json").write_text(
        json.dumps(to_json(result), indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    (output_dir / "REPORT.md").write_text(contract_report(result, title), encoding="utf-8")


# --- input ---------------------------------------------------------------------------

def read_text_files(paths: Sequence[Path]) -> pd.DataFrame:
    """``.txt`` files, or folders of them; the file name (without .txt) is the contract id.

    Other formats are refused rather than read as text: a PDF or Word file would otherwise
    become a page of binary noise that the classifier scores without complaint.
    """
    files: list[Path] = []
    for path in paths:
        if path.is_dir():
            files += sorted(path.glob("*.txt"))
        elif path.is_file():
            if path.suffix.lower() != ".txt":
                raise ValueError(f"{path} is not a .txt file; extract the contract's text first")
            files.append(path)
        else:
            raise FileNotFoundError(path)
    if not files:
        raise ValueError("no .txt contracts found in the given paths")
    stems = pd.Series([f.stem for f in files])
    if stems.duplicated().any():
        raise ValueError(f"two input files share a name, which is used as the contract id: "
                         f"{sorted(set(stems[stems.duplicated()]))}")
    return pd.DataFrame({"contract_id": [f.stem for f in files],
                         "text": [f.read_text(encoding="utf-8", errors="replace") for f in files]})


def read_split(split: str, limit: int | None = None) -> pd.DataFrame:
    """Contracts of one split from data/processed (duplicate ADUROBIOTECH copy excluded)."""
    from load_dataset import load_contracts

    splits = pd.read_csv(PROCESSED_DIR / "splits.csv")
    keep = splits.loc[splits["split"] == split, "contract_id"]
    contracts = load_contracts().set_index("contract_id").loc[keep, ["text"]].reset_index()
    return contracts.head(limit) if limit else contracts


def main() -> None:
    parser = argparse.ArgumentParser(description=(__doc__ or "").split("\n\n")[0],
                                     formatter_class=argparse.RawDescriptionHelpFormatter)
    source = parser.add_mutually_exclusive_group(required=True)
    source.add_argument("--input", type=Path, nargs="+", help=".txt contracts or folders of them")
    source.add_argument("--split", choices=["train", "val", "test"], help="contracts from data/processed")
    parser.add_argument("--limit", type=int, help="first N contracts of --split only")
    parser.add_argument("--reviewer-alias", action="append", default=[],
                        help="party name or role of the reviewer, e.g. Customer; repeatable")
    parser.add_argument("--no-assume-adverse", action="store_true",
                        help="do not read unknown-direction terms against the reviewer")
    parser.add_argument("--model-dir", type=Path, default=MODEL_DIR)
    parser.add_argument("--batch-size", type=int, default=16)
    parser.add_argument("--output-dir", type=Path,
                        help="default: results/pipeline/<split> or results/pipeline/input")
    args = parser.parse_args()
    if args.limit is not None and not args.split:
        parser.error("--limit only applies with --split")

    try:
        if args.split:
            contracts, name = read_split(args.split, args.limit), args.split
        else:
            contracts, name = read_text_files(args.input), "input"
        classifier = TransformerClassifier(args.model_dir, batch_size=args.batch_size)
    except (FileNotFoundError, ValueError) as error:
        parser.error(str(error))
    output_dir = args.output_dir or OUTPUT_DIR / name
    config = RuleConfig(assume_adverse_when_direction_unknown=not args.no_assume_adverse)

    print(f"model {args.model_dir.name} on {classifier.device}", flush=True)
    result = run_pipeline(contracts, classifier, args.reviewer_alias, config, verbose=True)
    write_outputs(result, output_dir, title=f"{name} ({len(contracts)} contracts)")
    top = result.contract_scores.head(10)[["rank", "priority", "score", "contract_id"]]
    print("\n" + top.to_string(index=False))
    print(f"\nwrote {output_dir.relative_to(PROJECT_DIR) if output_dir.is_relative_to(PROJECT_DIR) else output_dir}")


if __name__ == "__main__":
    main()
