"""
AEGIS corpus loader — reads three heterogeneous corpora into ONE normalized model.

Corpora:
  JHALAWAR  aegis-synthgen/output_5k            CSV   trafficking, Women Safety labels
  BENCH     aegis-benchmark/dataset_5k_final    JSONL trafficking, hash ledger, RBAC
  REDFORT   aegis-redfort/dataset_5k            JSONL terror plot, hawala/CCTV/explosives

Design: read-only over D:\\DATASET. No mutation of source. Everything cached in-memory.
"""
from __future__ import annotations

import csv
import json
import os
import re
import hashlib
from collections import Counter, defaultdict
from dataclasses import dataclass, field
from typing import Any

DATASET_ROOT = os.environ.get("AEGIS_DATASET_ROOT", r"D:\DATASET")

# ---------------------------------------------------------------- canonical model


@dataclass
class Corpus:
    key: str
    label: str
    title: str
    source_dir: str
    kind: str                     # "csv" | "jsonl"
    tables: dict = field(default_factory=dict)      # name -> list[dict]
    gt: dict = field(default_factory=dict)          # name -> list[dict]
    audit: dict = field(default_factory=dict)
    counts: dict = field(default_factory=dict)


CORPORA: dict[str, Corpus] = {}


# ------------------------------------------------------- identifier normalization

_NONDIG = re.compile(r"[^0-9]")


def norm_phone(raw: Any) -> str:
    """Collapse the 6 phone formats into one SYN-PH-####### key."""
    if not raw:
        return ""
    s = str(raw).strip()
    d = _NONDIG.sub("", s)
    if not d:
        return s
    # canonical: last 7 digits, SYN-PH- prefixed
    return "SYN-PH-" + d[-7:]


def norm_account(raw: Any) -> str:
    if not raw:
        return ""
    s = str(raw).strip()
    # 'acc-ref-777' is an intentional cross-case key, keep verbatim
    if s.lower().startswith("acc-ref"):
        return s.lower()
    return s


def norm_id(raw: Any) -> str:
    if not raw:
        return ""
    return str(raw).strip()


def norm_name(raw: Any) -> str:
    if not raw:
        return ""
    return re.sub(r"\s+", " ", str(raw).strip().lower())


# ----------------------------------------------------------------------- readers

def _read_csv(path: str) -> list[dict]:
    with open(path, "r", encoding="utf-8-sig", errors="replace", newline="") as f:
        return list(csv.DictReader(f))


def _read_jsonl(path: str) -> list[dict]:
    out = []
    with open(path, "r", encoding="utf-8", errors="replace") as f:
        for line in f:
            line = line.strip()
            if not line:
                continue
            try:
                out.append(json.loads(line))
            except json.JSONDecodeError:
                pass
    return out


def _read_json(path: str) -> Any:
    with open(path, "r", encoding="utf-8", errors="replace") as f:
        try:
            return json.load(f)
        except json.JSONDecodeError:
            return {}


def _scan(corpus: Corpus, data_sub="data", gt_sub="gt", audit_sub="audit"):
    base = corpus.source_dir
    d = os.path.join(base, data_sub)
    if os.path.isdir(d):
        for fn in sorted(os.listdir(d)):
            p = os.path.join(d, fn)
            if not os.path.isfile(p):
                continue
            name = os.path.splitext(fn)[0]
            if corpus.kind == "csv":
                corpus.tables[name] = _read_csv(p)
            else:
                corpus.tables[name] = _read_jsonl(p)
    g = os.path.join(base, gt_sub)
    if os.path.isdir(g):
        for fn in sorted(os.listdir(g)):
            if fn.lower().endswith(".csv"):
                corpus.gt[os.path.splitext(fn)[0]] = _read_csv(os.path.join(g, fn))
    a = os.path.join(base, audit_sub)
    if os.path.isdir(a):
        for fn in sorted(os.listdir(a)):
            p = os.path.join(a, fn)
            if fn.lower().endswith(".json"):
                corpus.audit[os.path.splitext(fn)[0]] = _read_json(p)
            elif fn.lower().endswith(".jsonl"):
                corpus.audit[os.path.splitext(fn)[0]] = _read_jsonl(p)


# ------------------------------------------------------------------ registration

def _reg(key, label, title, rel, kind, data_sub="data", gt_sub="gt", audit_sub="audit"):
    c = Corpus(key=key, label=label, title=title, source_dir=os.path.join(DATASET_ROOT, rel), kind=kind)
    _scan(c, data_sub, gt_sub, audit_sub)
    c.counts = {t: len(r) for t, r in c.tables.items()}
    CORPORA[key] = c
    return c


def load_all() -> dict[str, Corpus]:
    """Load every corpus. Safe to call once (idempotent)."""
    if CORPORA:
        return CORPORA

    # JHALAWAR — CSV corpus with Women Safety labels + Merkle root
    _reg("jhalawar", "JHALAWAR", "State-R1 origin-side trafficking probe (CASE_A / CASE_B)",
         r"aegis-synthgen\output_5k", "csv",
         data_sub="data", gt_sub="ground_truth", audit_sub="audit")

    # BENCH — JSONL corpus with hash-chained ledger, RBAC, tamper drills
    _reg("bench", "BENCH", "Interstate trafficking benchmark (CASE-SYN-A / CASE-SYN-B)",
         r"aegis-benchmark\dataset_5k_final", "jsonl")

    # REDFORT — terror-plot corpus, 5k scale
    _reg("redfort", "REDFORT", "Faridnagar plot: federal terror case (CASE_P / CASE_T)",
         r"aegis-redfort\dataset_5k", "jsonl")

    return CORPORA


# ------------------------------------------------------------- unified accessors

def table(corpus_key: str, name: str) -> list[dict]:
    c = CORPORA.get(corpus_key)
    return c.tables.get(name, []) if c else []


def corpus_meta(corpus_key: str) -> dict:
    c = CORPORA.get(corpus_key)
    if not c:
        return {}
    return {
        "key": c.key, "label": c.label, "title": c.title,
        "tables": c.counts, "total_records": sum(c.counts.values()),
        "gt_files": {k: len(v) for k, v in c.gt.items()},
        "audit_files": {k: (len(v) if isinstance(v, list) else 1) for k, v in c.audit.items()},
    }


def all_meta() -> list[dict]:
    return [corpus_meta(k) for k in CORPORA]


# ------------------------------------------------------- record-hash integrity

def canonical_hash(record: dict) -> str:
    """sha256 over sorted-keys JSON. Matches the generator's sealing scheme
    exactly: json.dumps(o, ensure_ascii=False, sort_keys=True)."""
    blob = json.dumps(record, ensure_ascii=False, sort_keys=True)
    return hashlib.sha256(blob.encode("utf-8")).hexdigest()


# --------------------------------------------------- SCHEMA DIALECT NORMALIZATION
# The three corpora use different column names for the same concept.
# Map every dialect onto ONE canonical vocabulary at load time.

FIELD_ALIASES = {
    # persons
    "person_id":               ("person_id", "person_record_id"),
    # aliases
    "alias_text":              ("alias_text",),
    # phones
    "phone_id":                ("phone_id", "synthetic_phone"),
    "owner_person_id":         ("person_id", "owner_person_record_id"),
    # cdr
    "caller":                  ("caller", "caller_id", "caller_phone_id"),
    "callee":                  ("callee", "callee_id", "callee_phone_id"),
    "duration":                ("duration", "duration_s", "duration_sec"),
    "cell_area":               ("cell_area", "cell_area_id"),
    # transactions
    "txn_id":                  ("txn_id", "transaction_id"),
    "sender":                  ("sender", "sender_person_id", "sender_account_id"),
    "receiver":                ("receiver", "receiver_person_id", "receiver_account_id"),
    "amount":                  ("amount",),
    "amount_text":             ("amount_text", "amount_display"),
    "account_ref":             ("account_ref", "account_id"),
    # documents
    "doc_id":                  ("doc_id", "document_id"),
    "document_type":           ("document_type",),
    "ocr_text":                ("ocr_text", "transcript_text"),
    "raw_text":                ("raw_text",),
    # events
    "event_id":                ("event_id",),
    "timestamp":               ("timestamp", "timestamp_display"),
    "location_id":             ("location_id",),
    "vehicle_id":              ("vehicle_id",),
    "vehicle_event_id":        ("vehicle_event_id",),
    "sighting_id":             ("sighting_id",),
    "slip_id":                 ("slip_id",),
    "query_id":                ("query_id",),
    "purchase_id":             ("purchase_id",),
    "case_id":                 ("case_id",),
    "evidence_id":             ("evidence_id",),
    "cdr_id":                  ("cdr_id",),
    "relationship_id":         ("relationship_id", "candidate_id"),
    "source_entity":           ("source_entity", "src_ref"),
    "target_entity":           ("target_entity", "dst_ref"),
    "relationship_type":       ("relationship_type",),
    # financial account
    "acc_id":                  ("acc_id", "account_id"),
    "holder":                  ("holder", "owner_person_record_id"),
}

# canonical table name -> dialect table names (first present wins)
TABLE_ALIASES = {
    "person":           ("person", "persons"),
    "alias":            ("alias", "aliases"),
    "phone":            ("phone", "phones"),
    "cdr_event":        ("cdr_event", "cdr_events"),
    "financial_transaction": ("financial_transaction", "financial_transactions"),
    "financial_account":("financial_account", "financial_accounts"),
    "document":         ("document", "documents", "fir_complaint_documents",
                         "police_reports", "intelligence_notes", "audio_transcripts"),
    "event":            ("event", "events"),
    "timeline_event":   ("timeline_event", "timeline_events"),
    "location":         ("location", "locations"),
    "vehicle":          ("vehicle", "vehicles"),
    "vehicle_event":    ("vehicle_event", "vehicle_events"),
    "case":             ("case", "cases"),
    "relationship":     ("relationship", "relationships"),
    "cctv_sighting":    ("cctv_sighting",),
    "hawala_slip":      ("hawala_slip",),
    "explosive_cache":  ("explosive_cache",),
    "forensic_report":  ("forensic_report",),
    "internet_query_log": ("internet_query_log",),
    "ecommerce_purchase": ("ecommerce_purchase",),
}

# tables that must be MERGED rather than first-wins
MERGE_TABLES = {"document", "relationship"}


def _canon_row(row: dict) -> dict:
    """Translate one source row into the canonical vocabulary."""
    if not row:
        return row
    inv = {}
    for canon, aliases in FIELD_ALIASES.items():
        for a in aliases:
            if a in row and row[a] not in (None, ""):
                inv.setdefault(a, canon)
    out = {}
    for k, v in row.items():
        out[inv.get(k, k)] = v
    return out


def canon_table(corpus_key: str, canon_name: str) -> list[dict]:
    """Canonical view of a table across all dialects."""
    c = CORPORA.get(corpus_key)
    if not c:
        return []
    out = []
    for dialect in TABLE_ALIASES.get(canon_name, (canon_name,)):
        rows = c.tables.get(dialect)
        if rows:
            out.extend(_canon_row(r) for r in rows)
            if canon_name not in MERGE_TABLES:
                break
    return out


def canon_index(corpus_key: str) -> dict:
    """Map dialect table names -> canonical names, for diagnostics."""
    c = CORPORA.get(corpus_key)
    if not c:
        return {}
    m = {}
    for canon, dialects in TABLE_ALIASES.items():
        for d in dialects:
            if d in c.tables:
                m.setdefault(canon, []).append(d)
    return m
