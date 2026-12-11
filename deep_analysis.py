"""
Deep Analysis — one button, deterministic analytics, one AI summary.

    Graph analysis
  + Money analysis
  + Timeline analysis
  + Cross-case analysis
        |
        v
  ONE synthesis (LLM if configured, else a structured report)

Deliberately NOT six autonomous agents (master doc: avoid building many
autonomous agents). Everything here is exact computation; the LLM only
writes prose around the computed numbers.
"""
from __future__ import annotations

import json
from collections import Counter, defaultdict
from datetime import datetime

import engine


def deep_analysis(corpus_key: str) -> dict:
    """Run every analytic pass and bundle them for synthesis."""
    out: dict = {"corpus": corpus_key, "passes": [], "sections": {}}

    def note(name: str):
        out["passes"].append(name)

    # ---- 1. graph analysis
    note("graph_analysis")
    gm = engine.graph_metrics(corpus_key)
    out["sections"]["graph"] = {
        "nodes": gm.get("nodes"),
        "edges": gm.get("edges"),
        "density": gm.get("density"),
        "communities": gm.get("n_communities"),
        "components": gm.get("n_components"),
        "largest_component": gm.get("largest_component"),
        "candidate_intermediaries": gm.get("candidate_intermediaries", [])[:5],
        "top_betweenness": gm.get("top_betweenness", [])[:5],
    }

    # ---- 2. money analysis
    note("financial_analysis")
    fin = engine.financial_analysis(corpus_key)
    out["sections"]["money"] = {
        "total_volume": fin.get("total_volume"),
        "total_transactions": fin.get("total_transactions"),
        "channels": fin.get("channels"),
        "consolidation_accounts": (fin.get("consolidation_accounts") or [])[:5],
        "bursts": (fin.get("bursts") or [])[:5],
    }

    # ---- 3. timeline analysis
    note("timeline_analysis")
    tl = engine.unified_timeline(corpus_key, limit=400)
    evs = tl.get("events") or []
    by_type = Counter(e.get("type") for e in evs)
    span = None
    if evs:
        ts = [e.get("sort") for e in evs if e.get("sort")]
        if ts:
            lo, hi = min(ts), max(ts)
            span = {"start": datetime.fromtimestamp(lo).isoformat(timespec="minutes"),
                    "end": datetime.fromtimestamp(hi).isoformat(timespec="minutes"),
                    "days": round((hi - lo) / 86400, 1)}
    out["sections"]["timeline"] = {
        "total_events": tl.get("total", len(evs)),
        "by_type": dict(by_type.most_common()),
        "span": span,
        "first": (evs[0] if evs else None),
        "last": (evs[-1] if evs else None),
    }

    # ---- 4. cross-case analysis
    note("cross_case_analysis")
    cases = engine.cases(corpus_key)
    xcase = []
    for c in cases:
        cid = c.get("case_id") or c.get("id")
        if not cid:
            continue
        try:
            sub = engine.graph_metrics(corpus_key, case_id=cid)
        except Exception:
            continue
        xcase.append({
            "case_id": cid,
            "case_name": c.get("case_name") or c.get("name") or cid,
            "status": c.get("status"),
            "nodes": sub.get("nodes"),
            "edges": sub.get("edges"),
            "communities": sub.get("n_communities"),
            "top_intermediary": (sub.get("candidate_intermediaries") or [{}])[0].get("name"),
        })
    out["sections"]["cross_case"] = xcase

    # ---- 5. integrity (evidence chain)
    note("integrity_check")
    try:
        integ = engine.tamper_status(corpus_key, None)
        out["sections"]["integrity"] = {
            "chain_intact": integ.get("chain_intact"),
            "sealed_entries": integ.get("sealed_entries"),
            "detected_tamper": integ.get("detected"),
            "results": integ.get("results"),
        }
    except Exception as e:
        out["sections"]["integrity"] = {"error": str(e)}

    # ---- headline finding, deterministic
    top = (gm.get("candidate_intermediaries") or [{}])[0]
    cons = (fin.get("consolidation_accounts") or [{}])[0]
    out["headline"] = {
        "intermediary": {
            "person_id": top.get("person_id"),
            "name": top.get("name"),
            "degree": top.get("degree"),
            "cdr_contacts": top.get("cdr_contacts"),
            "composite_hub_score": top.get("composite_hub_score"),
            "appears_in_documents": top.get("appears_in_documents"),
        },
        "consolidation": {
            "account": cons.get("account"),
            "in_count": cons.get("in_count"),
            "out_count": cons.get("out_count"),
            "in_volume": cons.get("in_volume"),
        },
        "case_count": len(xcase),
        "timeline_events": tl.get("total", len(evs)),
    }
    return out


def synthesize_report(da: dict) -> str:
    """Deterministic prose summary of the deep-analysis result.

    Used when no LLM is configured. If an LLM is configured, this text is
    handed to the model as grounded context — it must never invent facts
    beyond this payload.
    """
    h = da.get("headline") or {}
    i = h.get("intermediary") or {}
    c = h.get("consolidation") or {}
    sec = da.get("sections") or {}
    g = sec.get("graph") or {}
    t = sec.get("timeline") or {}

    parts: list[str] = []

    parts.append(
        f"DEEP ANALYSIS · {da.get('corpus', '').upper()}\n"
        f"Graph: {g.get('nodes')} entities, {g.get('edges')} relationships, "
        f"{g.get('communities')} communities, density {g.get('density')}.\n"
        f"Timeline: {h.get('timeline_events')} events across "
        f"{(t.get('span') or {}).get('days', '—')} days.\n"
        f"Cases: {h.get('case_count')} in scope."
    )

    if i.get("person_id"):
        docs = "absent from every source document" if not i.get("appears_in_documents") \
            else "appears in source documents"
        parts.append(
            f"\nHEADLINE — POTENTIAL NETWORK INTERMEDIARY\n"
            f"{i.get('name')} ({i.get('person_id')}): degree {i.get('degree')}, "
            f"{i.get('cdr_contacts')} call records, composite hub score "
            f"{i.get('composite_hub_score')}. {docs}. This is a structural "
            f"pattern, not a conclusion of wrongdoing."
        )
    if c.get("account"):
        parts.append(
            f"\nFINANCIAL — CONSOLIDATION\n"
            f"Account {c.get('account')} received "
            f"₹{c.get('in_volume', 0):,} across {c.get('in_count')} inbound "
            f"vs {c.get('out_count')} outbound transfers. Flagged for analyst review."
        )
    cc = sec.get("cross_case") or []
    if cc:
        lines = [f"\nCROSS-CASE"]
        for x in cc:
            lines.append(
                f"- {x.get('case_name')} ({x.get('case_id')}): {x.get('nodes')} nodes, "
                f"{x.get('edges')} edges, top intermediary {x.get('top_intermediary') or '—'}")
        parts.append("\n".join(lines))
    integ = sec.get("integrity") or {}
    if integ:
        parts.append(
            f"\nINTEGRITY\n"
            f"Hash chain {'INTACT' if integ.get('chain_intact') else 'BROKEN'} · "
            f"{integ.get('sealed_entries')} sealed entries · "
            f"{integ.get('detected_tamper', 0)} tampered records detected."
        )
    parts.append(
        "\nNOTE: every figure above is computed from source records. "
        "Human confirmation is mandatory before any action."
    )
    return "\n".join(parts)


if __name__ == "__main__":
    import sys
    import data
    if hasattr(sys.stdout, "reconfigure"):
        try:
            sys.stdout.reconfigure(encoding="utf-8")
        except Exception:
            pass
    if not data.CORPORA:
        print("[*] Loading AEGIS corpora...")
        data.load_all()
    corpus = sys.argv[1] if len(sys.argv) > 1 else "redfort"
    print(f"[*] Running Deep Analysis on corpus: {corpus}\n")
    res = deep_analysis(corpus)
    print(synthesize_report(res))

