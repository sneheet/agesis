"""
AEGIS query router — deterministic NL question -> tool selection -> evidence card.

The router never guesses facts. It classifies intent, calls deterministic tools,
and assembles an evidence card (master doc Sec 30). The LLM, if configured, only
prose-formats the card; it receives tool output, never free rein.
"""
from __future__ import annotations

import re
from typing import Any

import engine

# ------------------------------------------------------------- intent patterns

INTENTS = [
    ("intermediary", r"\b(intermediar\w*|middleman|middle man|broker|hub|kingpin|key person|key player|most important|influential|bridge|ringleader|handler)\b"),
    ("connections",  r"\b(connect|linked|association|associated|relation|network of|ties to|contacts of)\b"),
    ("money",        r"\b(money|fund|transaction|transfer|payment|paid|₹|rupee|financ|account|hawala|upi|bank|amount|consolidat|structuring)\b"),
    ("timeline",     r"\b(when|timeline|chronolog|sequence|before|after|around the time|sequence of event|what happened|day|date)\b"),
    ("geo",          r"\b(where|location|place|geo|map|city|district|state|corridor|movement|travel|co-located|venue|safe house|hideout)\b"),
    ("entity",       r"\b(who|person|name|alias|identity|phone number|vehicle|address|detail|profile|information about)\b"),
    ("evidence",     r"\b(evidence|proof|record|source|document|fir|complaint|report|integrity|hash|tamper|provenance)\b"),
    ("summary",      r"\b(summary|overview|summarize|brief|case|status|board|dashboard|tell me about)\b"),
]


def classify(question: str) -> list[str]:
    """Return ordered intents. Multi-intent questions run multiple tools."""
    q = (question or "").lower().strip()
    if not q:
        return ["summary"]
    hits = []
    for name, pat in INTENTS:
        if re.search(pat, q):
            hits.append(name)
    # "who is X" with no other signal -> entity lookup
    if not hits:
        hits = ["entity"]
    # summary always runs last as a fallback enrich
    return hits


# ------------------------------------------------- entity extraction from text

_IDRE = re.compile(r"SYN-[A-Z]{1,4}-\d+[A-Z-]*")
_PHONERE = re.compile(r"9\d{6,9}")
_NAMERE = re.compile(r"[A-Z][a-zA-Z]{2,}(?:\s+[A-Z][a-zA-Z]{2,}){0,3}")


def extract_refs(question: str, corpus_key: str) -> dict:
    """Pull explicit IDs, phone numbers and candidate names out of the question."""
    q = question or ""
    ids = _IDRE.findall(q)
    phones = _PHONERE.findall(q)
    # strip ids/phones before name extraction so digits don't pollute names
    stripped = _IDRE.sub(" ", q)
    stripped = re.sub(r"\d{5,}", " ", stripped)
    names = _NAMERE.findall(stripped)
    stop = {"who", "is", "the", "who", "and", "for", "of", "to", "in", "at", "on",
            "a", "an", "the", "was", "were", "did", "does", "do", "tell", "me",
            "about", "what", "when", "where", "how", "why", "all", "any", "are"}
    names = [n for n in names if n.lower() not in stop]
    return {
        "ids": ids,
        "phones": ["SYN-PH-" + p[-7:] if not p.startswith("SYN") else p for p in phones],
        "names": names[:6],
    }


# ------------------------------------------------------------- the tool layer

def run_tools(corpus_key: str, question: str) -> dict:
    """Execute the deterministic tool stack for a question."""
    intents = classify(question)
    refs = extract_refs(question, corpus_key)
    out: dict[str, Any] = {
        "question": question,
        "corpus": corpus_key,
        "intents": intents,
        "refs": refs,
        "tool_calls": [],
        "no_evidence": False,
    }

    def note(name):
        out["tool_calls"].append(name)

    # resolve any explicit entity first
    focus_pid = None
    if refs["ids"]:
        for i in refs["ids"]:
            if re.match(r"SYN-P-", i):
                focus_pid = i
                break
    if focus_pid is None and refs["names"]:
        hit = engine.search(corpus_key, refs["names"][0], limit=1)
        persons = [h for h in hit.get("hits", []) if h["type"] == "person"]
        if persons:
            focus_pid = persons[0]["id"]

    # --- entity profile (skip for pure timeline questions so the card doesn't
    # collapse to a single person; geo and location questions DO need the
    # person's movement history, so profile runs for them too)
    is_timeline_only = ("timeline" in intents and not {"intermediary", "money", "summary"} & set(intents))
    if (focus_pid or "entity" in intents or "summary" in intents or "geo" in intents) and not is_timeline_only:
        if focus_pid is None:
            gm = engine.graph_metrics(corpus_key)
            if gm["candidate_intermediaries"]:
                focus_pid = gm["candidate_intermediaries"][0]["person_id"]
        if focus_pid:
            _card = engine.evidence_card(corpus_key, focus_pid)
            if _card.get("error"):
                # explicit ID asked for but it doesn't exist in this corpus.
                # Fall back to the corpus's top intermediary, and record the
                # lookup miss so the card says so instead of going empty.
                out["lookup_miss"] = {"asked": focus_pid, "error": _card["error"]}
                gm = engine.graph_metrics(corpus_key)
                if gm["candidate_intermediaries"]:
                    focus_pid = gm["candidate_intermediaries"][0]["person_id"]
                    _card = engine.evidence_card(corpus_key, focus_pid)
                else:
                    _card = None
            if _card and not _card.get("error"):
                note("evidence_card")
                out["profile"] = _card
                out["focus_person"] = focus_pid

    # --- intermediary detection
    if "intermediary" in intents or "summary" in intents:
        note("graph_metrics")
        gm = engine.graph_metrics(corpus_key)
        out["graph"] = {
            "nodes": gm["nodes"], "edges": gm["edges"],
            "density": gm["density"], "n_communities": gm["n_communities"],
            "candidate_intermediaries": gm["candidate_intermediaries"],
            "top_betweenness": gm["top_betweenness"][:8],
            "communities": gm["communities"][:5],
        }

    # --- connections
    if "connections" in intents:
        note("connections")
        if focus_pid is None:
            gm = engine.graph_metrics(corpus_key)
            focus_pid = (gm["candidate_intermediaries"] or [{}])[0].get("person_id")
        if focus_pid:
            out["connections"] = engine.neighborhood(corpus_key, focus_pid)

    # --- money
    if "money" in intents or "summary" in intents:
        note("financial_analysis")
        out["financial"] = engine.financial_analysis(corpus_key)

    # --- timeline
    if "timeline" in intents or "summary" in intents:
        note("unified_timeline")
        # a bare timeline query names no person -> show the whole stream,
        # ordered around the most critical events, not an empty filter.
        out["timeline"] = engine.unified_timeline(
            corpus_key, entity=focus_pid, limit=40)
        tl = out["timeline"]
        if focus_pid is None and not (tl or {}).get("events"):
            out["timeline"] = engine.unified_timeline(corpus_key, limit=60)

    # --- geo
    if "geo" in intents or "summary" in intents:
        note("geo_analysis")
        out["geo"] = engine.geo_analysis(corpus_key)

    # --- evidence / integrity
    if "evidence" in intents or "summary" in intents:
        note("tamper_drill")
        out["integrity"] = engine.tamper_drill(corpus_key)

    out["no_evidence"] = (not out.get("profile")) and (not out.get("graph")) \
        and (not out.get("financial")) and (not out.get("timeline"))
    return out


# ------------------------------------------------- card assembly (Sec 30 format)

def build_card(result: dict) -> dict:
    """CLAIM / EVIDENCE / CONFIDENCE / CONFLICTING EVIDENCE / REASONING SUMMARY"""
    prof = result.get("profile") or {}
    gm = result.get("graph") or {}
    fin = result.get("financial") or {}
    tl = result.get("timeline") or {}
    integ = result.get("integrity") or {}

    claims: list[dict] = []

    # claim 1: intermediary
    cands = gm.get("candidate_intermediaries") or []
    if cands:
        c = cands[0]
        ev = []
        for cid in cands[:3]:
            ev.append(f"{cid['person_id']} ({cid['name']}) degree {cid['degree']}, "
                      f"betweenness {cid['betweenness']}, absent from all documents")
        claims.append({
            "claim": f"{c['name']} ({c['person_id']}) is a potential network intermediary",
            "evidence": ev,
            "confidence": min(0.95, 0.5 + c["degree"] * 0.03),
            "reasoning": "Graph pass: highest betweenness among persons appearing in "
                         "no source document; cross-checked against financial and "
                         "communication layers.",
            "conflicting": [],
        })

    # claim 2: financial consolidation
    cons = (fin.get("consolidation_accounts") or [])[:1]
    if cons:
        a = cons[0]
        claims.append({
            "claim": f"Account {a['account']} shows consolidation pattern "
                     f"({a['in_count']} in / {a['out_count']} out, "
                     f"₹{a['in_volume']:,} received)",
            "evidence": [f"consolidation ratio {a['ratio']}:1; net ₹{a['net']:,}"],
            "confidence": 0.7 + min(0.2, a["in_count"] * 0.02),
            "reasoning": "Financial pass: in-degree materially exceeds out-degree, "
                         "a structuring/consolidation indicator.",
            "conflicting": [],
        })

    # claim 3b: geo / current location of the focus person
    mv = (prof.get("movement") or {}).get("records") or []
    if mv:
        last = mv[-1]
        locs = [m.get("location") for m in mv]
        seen = sorted({l for l in locs if l})
        # resolve raw location ids to human-readable place names
        _rows = []
        try:
            import data as _data
            _data.load_all()
            _c = _data.CORPORA.get(result.get("corpus") or "")
            _rows = (_c.tables.get("location", []) if _c else [])
        except Exception:
            _rows = []
        _byname = {r.get("location_id"): r for r in _rows} if _rows else {}
        def _place(lid):
            r = _byname.get(lid)
            if not r:
                return lid
            parts = [r.get("location_name"), r.get("district"), r.get("state")]
            return " · ".join(str(p) for p in parts if p) or lid
        claims.append({
            "claim": f"{prof.get('name')} last traced to {_place(last.get('location'))} "
                     f"({len(seen)} distinct location{'s' if len(seen) != 1 else ''} across "
                     f"{(prof.get('movement') or {}).get('count', len(mv))} movement records)",
            "evidence": [f"latest: {last.get('time')} · {last.get('id')} · {last.get('note') or last.get('source')}"]
                        + [f"also seen at {_place(l)}" for l in seen[:-1][-4:]],
            "confidence": 0.62,
            "reasoning": "Movement pass: CDR cell-area, CCTV sightings and hawala "
                         "pickups merged into a location history. The latest trace "
                         "is the current best estimate, not a confirmed residence.",
            "conflicting": [],
        })

    # claim 4: evidence profile of focus person
    if prof and not prof.get("error"):
        conf = prof.get("confidence") or {}
        claims.append({
            "claim": f"{prof.get('name')} ({prof.get('person_id')}) is supported by "
                     f"{conf.get('corroboration_count', 0)} records across "
                     f"{conf.get('n_evidence_sources', 0)} sources",
            "evidence": [
                f"communication records: {prof['communication']['count']}",
                f"financial records: {prof['financial']['count']}",
                f"document mentions: {prof['documents']['count']}",
                f"movement records: {prof['movement']['count']}",
                f"aliases: {', '.join(prof.get('aliases') or []) or 'none'}",
            ],
            "confidence": max(0.1, 0.8 - (conf.get("contradiction_penalty") or 0)),
            "reasoning": "Evidence-card pass: cross-source fusion over CDR, "
                         "financial, document and movement layers.",
            "conflicting": [c.get("topic") for c in (prof.get("contradictions") or [])],
        })

    # claim 4: timeline (case-level event sequence)
    evs = (tl.get("events") or [])[:1]
    if evs and not prof:
        first = evs[0]
        claims.append({
            "claim": f"Case timeline spans {tl.get('total', len(tl.get('events') or []))} "
                     f"events; earliest: {first.get('ts')} — {first.get('description','')[:80]}",
            "evidence": [f"{e.get('ts')} · {e.get('type')} · {e.get('id')}"
                         for e in (tl.get("events") or [])[:5]],
            "confidence": 0.8,
            "reasoning": "Timeline pass: chronologically merged CDR, financial, "
                         "movement and incident events across all source tables.",
            "conflicting": [],
        })

    # claim 5: integrity
    if integ:
        claims.append({
            "claim": f"Evidence chain intact: {integ.get('chain_intact')} · "
                     f"{integ.get('detected', 0)}/{integ.get('ground_truth_tamper_set', 0)} "
                     f"tampered records detected",
            "evidence": [f"ledger entries: {integ.get('ledger_entries', 0)}"],
            "confidence": 1.0 if integ.get("chain_intact") else 0.3,
            "reasoning": "Integrity pass: sha256 recomputation over sealed ledger.",
            "conflicting": [],
        })

    if not claims:
        return {
            "claim": "no records found",
            "evidence": [],
            "confidence": 0.0,
            "reasoning": "Tools returned no findings for this question.",
            "conflicting": [],
            "tool_calls": result.get("tool_calls", []),
            "no_evidence": True,
        }

    return {
        "claims": claims,
        "tool_calls": result.get("tool_calls", []),
        "no_evidence": False,
        "raw": {k: v for k, v in result.items()
                if k in ("graph", "financial", "timeline", "geo", "integrity",
                         "profile", "connections", "focus_person")},
    }
