"""
AEGIS INTELLIGENCE PLATFORM — API server.

Deterministic analytics + evidence cards. Optional LLM prose layer gated on
env vars; if absent the app runs in no-LLM mode (master doc Q45 requirement).

Run:
  set AEGIS_LLM_API_KEY=...      (optional)
  uvicorn app:app --port 8123 --reload
"""
from __future__ import annotations

import os
import time
from typing import Any

from fastapi import Depends, FastAPI, HTTPException, Query, Request, Response
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse, JSONResponse
from fastapi.staticfiles import StaticFiles

# ---- load .env (if python-dotenv is present) so OmniRoute config in the
# ---- project .env is picked up without exporting env vars by hand.
try:
    from dotenv import load_dotenv
    load_dotenv()
except Exception:
    # fallback: parse .env ourselves; never printed, never logged
    _p = os.path.join(os.path.dirname(os.path.abspath(__file__)), ".env")
    if os.path.exists(_p):
        with open(_p, encoding="utf-8") as _f:
            for _line in _f:
                _line = _line.strip()
                if _line and not _line.startswith("#") and "=" in _line:
                    _k, _v = _line.split("=", 1)
                    os.environ.setdefault(_k.strip(), _v.strip())

import data as data_mod
import deep_analysis
import engine
import neo_service
import router

# ------------------------------------------------------------------ auth layer
from auth.database import get_db, init_db
from auth.dependencies import get_current_user, require_role
from auth.audit import write_audit_event
from auth.models import User
from auth.rbac import (
    ACT_QUERY, ACT_VIEW_GRAPH, ACT_VIEW_TIMELINE, ACT_VIEW_FINANCIAL,
    ACT_VIEW_GEO, ACT_VIEW_EVIDENCE, ACT_VIEW_EVIDENCE_DOCS,
    ACT_DEEP_ANALYSIS, ACT_VIEW_INTEGRITY, ACT_VIEW_ER, ACT_SEARCH,
    ACT_VIEW_NEO4J, ACT_VIEW_OVERVIEW, ACT_VIEW_NEIGHBORHOOD,
)
from auth.routes_auth import router as auth_router
from auth.routes_admin import router as admin_router
from sqlalchemy.orm import Session

# ------------------------------------------------------------------ startup

app = FastAPI(title="AEGIS Intelligence", version="1.0")

# CORS — restrict to same origin; credentials must be allowed for cookie auth
app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://127.0.0.1:8123", "http://localhost:8123"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


# Security-header middleware
@app.middleware("http")
async def _security_headers(request: Request, call_next):
    response = await call_next(request)
    response.headers["X-Content-Type-Options"] = "nosniff"
    response.headers["X-Frame-Options"] = "DENY"
    response.headers["Referrer-Policy"] = "strict-origin-when-cross-origin"
    response.headers["Cache-Control"] = "no-store"
    return response


# Include auth + admin routers
app.include_router(auth_router, prefix="/api")
app.include_router(admin_router, prefix="/api")


_START = time.time()
_LOADED = False


@app.on_event("startup")
def _load():
    global _LOADED
    init_db()          # create auth DB + seed default admin on first run
    data_mod.load_all()
    _LOADED = True


def _corpora():
    if not _LOADED:
        data_mod.load_all()
    return data_mod.CORPORA


def _require(key: str) -> str:
    if key not in _corpora():
        raise HTTPException(404, f"unknown corpus '{key}'")
    return key


# ------------------------------------------------------------------ LLM layer

_LLM_CFG = {
    "api_key": os.environ.get("AEGIS_LLM_API_KEY") or os.environ.get("ATRIA_API_KEY", ""),
    "base_url": os.environ.get("AEGIS_LLM_BASE_URL") or os.environ.get("ATRIA_BASE_URL", ""),
    "model": os.environ.get("AEGIS_LLM_MODEL") or os.environ.get("ATRIA_MODEL", ""),
}


def llm_available() -> bool:
    return bool(_LLM_CFG["api_key"] and _LLM_CFG["base_url"] and _LLM_CFG["model"])


def llm_synthesize(question: str, card: dict) -> str | None:
    """The LLM only prose-formats an already-assembled evidence card.
    It receives tool output, never free rein. Returns None on any failure."""
    if not llm_available():
        return None
    try:
        from openai import OpenAI
    except ImportError:
        return None
    import json
    try:
        client = OpenAI(api_key=_LLM_CFG["api_key"], base_url=_LLM_CFG["base_url"])
        system = (
            "You are the AEGIS investigation assistant. You are given an "
            "evidence card produced by deterministic tools. Write an investigator "
            "brief from it. Rules: cite evidence IDs; never invent facts; never "
            "declare guilt; use 'potential connection'/'investigative lead'; "
            "mention uncertainty; if the card says no_evidence, answer 'no "
            "records found'. Do not add information that is not in the card."
        )
        resp = client.chat.completions.create(
            model=_LLM_CFG["model"],
            messages=[
                {"role": "system", "content": system},
                {"role": "user", "content": json.dumps(card, ensure_ascii=False,
                                                       default=str)[:12000]},
            ],
            temperature=0.2,
            max_tokens=900,
            timeout=45,
        )
        txt = resp.choices[0].message.content
        return txt or None
    except Exception:
        return None


# ------------------------------------------------------------------ health

@app.get("/api/health")
def health():
    """Public endpoint — no auth required (used by browser boot sequence)."""
    corpora = _corpora()
    return {
        "status": "online",
        "corpora": list(corpora),
        "records": sum(sum(c.counts.values()) for c in corpora.values()),
        "uptime_s": round(time.time() - _START, 1),
        "llm": "configured" if llm_available() else "not_configured_deterministic_mode",
    }


@app.get("/api/corpora")
def corpora(user: User = Depends(require_role(ACT_VIEW_OVERVIEW))):
    return data_mod.all_meta()


@app.get("/api/corpora/{key}")
def corpus_detail(key: str, user: User = Depends(require_role(ACT_VIEW_OVERVIEW))):
    _require(key)
    m = data_mod.corpus_meta(key)
    m["cases"] = engine.cases(key)
    m["canon_tables"] = data_mod.canon_index(key)
    return m


# ------------------------------------------------------------------ query

@app.post("/api/query")
def ask(
    payload: dict,
    request: Request,
    user: User = Depends(require_role(ACT_QUERY)),
    db: Session = Depends(get_db),
):
    """Main investigator endpoint. NL question -> tools -> evidence card.
    Optionally prose-synthesized by the LLM if configured."""
    key = _require(payload.get("corpus", "jhalawar"))
    question = (payload.get("question") or "").strip()
    if not question:
        raise HTTPException(400, "question required")
    t0 = time.time()
    result = router.run_tools(key, question)
    card = router.build_card(result)
    card["latency_ms"] = round((time.time() - t0) * 1000)
    if llm_available():
        card["narrative"] = llm_synthesize(question, card)
    # Audit: log the query with tool calls and intents
    write_audit_event(
        db, action="QUERY_SUBMITTED", result="success",
        user_id=user.id, username=user.username, role=user.role,
        corpus=key, ip=request.client.host if request.client else None,
        user_agent=request.headers.get("user-agent", ""),
        metadata={
            "question_length": len(question),
            "intents": result.get("intents", []),
            "tool_calls": result.get("tool_calls", []),
            "no_evidence": card.get("no_evidence", False),
            "latency_ms": card["latency_ms"],
        },
    )
    return card


# ------------------------------------------------------------------ deep analysis

@app.post("/api/{key}/deep-analysis")
def run_deep_analysis(
    key: str,
    payload: dict = None,
    request: Request = None,
    user: User = Depends(require_role(ACT_DEEP_ANALYSIS)),
    db: Session = Depends(get_db),
):
    """RUN DEEP ANALYSIS — graph + money + timeline + cross-case + integrity,
    then ONE synthesis (LLM if configured, else the deterministic report).

    An optional 'question' runs the full deterministic investigator pipeline
    too, so the analyst can ask one deep question and get both the raw passes
    and a tool-backed answer to it.

    Deliberately not six autonomous agents (master doc). All inputs to the
    synthesis are computed here; the model only writes prose.
    """
    _require(key)
    payload = payload or {}
    question = (payload.get("question") or "").strip()
    t0 = time.time()
    da = deep_analysis.deep_analysis(key)
    report = deep_analysis.synthesize_report(da)

    qa = None
    if question:
        try:
            res = router.run_tools(key, question)
            card = router.build_card(res)
            qa = {
                "question": question,
                "claims": card.get("claims") or [],
                "evidence": card.get("evidence") or [],
                "no_evidence": bool(card.get("no_evidence")),
            }
            if llm_available():
                qa["narrative"] = llm_synthesize(question, card)
        except Exception as e:
            qa = {"question": question, "claims": [], "error": str(e)[:200]}

    out = {
        "corpus": key,
        "passes": da.get("passes"),
        "headline": da.get("headline"),
        "sections": da.get("sections"),
        "report": report,
        "question": question or None,
        "qa": qa,
        "narrative": None,
        "latency_ms": round((time.time() - t0) * 1000),
        "llm": "not_configured_deterministic_mode",
    }
    if llm_available():
        # hand the model ONLY the computed report; it may not add facts
        out["narrative"] = llm_synthesize(
            "RUN DEEP ANALYSIS",
            {"claims": [{"claim": "Deep analysis report",
                         "evidence": [report]}]},
        )
        out["llm"] = "configured"
    return out


@app.get("/api/{key}/typed-graph")
def typed_graph(key: str, user: User = Depends(require_role(ACT_VIEW_GRAPH))):
    """Typed relationship graph: Person->Phone, Person->Account, etc."""
    _require(key)
    return engine.typed_graph_stats(key)


# ------------------------------------------------------------------ graph

@app.get("/api/{key}/graph")
def graph(
    key: str,
    case_id: str | None = Query(None),
    request: Request = None,
    user: User = Depends(require_role(ACT_VIEW_GRAPH)),
    db: Session = Depends(get_db),
):
    _require(key)
    gm = engine.graph_metrics(key, case_id)
    # add node/edge payload for the canvas
    G = engine.build_graph(key, case_id)
    er = engine.build_er(key)
    nodes = []
    for n, d in G.nodes(data=True):
        nodes.append({
            "id": n, "name": d.get("name", n),
            "degree": G.degree(n),
            "role_hint": d.get("role_hint", ""),
            "risk_signal": d.get("risk_signal", ""),
        })
    edges = []
    ev = G.graph.get("edge_evidence", {})
    kind = G.graph.get("edge_kind", {})
    for a, b in G.edges():
        edges.append({"a": a, "b": b, "kind": kind.get((a, b), "related"),
                      "evidence": ev.get((a, b), [])})
    write_audit_event(
        db, action="VIEW_GRAPH", result="success",
        user_id=user.id, username=user.username, role=user.role,
        corpus=key, case_id=case_id,
        ip=request.client.host if request and request.client else None,
    )
    return {"metrics": gm, "nodes": nodes, "edges": edges}


@app.get("/api/{key}/neighborhood/{person_id}")
def neighborhood(
    key: str, person_id: str, depth: int = 2,
    user: User = Depends(require_role(ACT_VIEW_NEIGHBORHOOD)),
):
    _require(key)
    return engine.neighborhood(key, person_id, depth)


# ------------------------------------------------------------------ timeline

@app.get("/api/{key}/timeline")
def timeline(
    key: str,
    entity: str | None = Query(None),
    case_id: str | None = Query(None),
    limit: int = Query(200, le=800),
    user: User = Depends(require_role(ACT_VIEW_TIMELINE)),
):
    _require(key)
    return engine.unified_timeline(key, entity, case_id, limit)


# ------------------------------------------------------------------ financial

@app.get("/api/{key}/financial")
def financial(
    key: str,
    user: User = Depends(require_role(ACT_VIEW_FINANCIAL)),
):
    _require(key)
    return engine.financial_analysis(key)


# ------------------------------------------------------------------ geo

@app.get("/api/{key}/geo")
def geo(key: str, user: User = Depends(require_role(ACT_VIEW_GEO))):
    _require(key)
    return engine.geo_analysis(key)


# ------------------------------------------------------------------ evidence

@app.get("/api/{key}/evidence/{person_id}")
def evidence_card(
    key: str, person_id: str,
    request: Request,
    user: User = Depends(require_role(ACT_VIEW_EVIDENCE)),
    db: Session = Depends(get_db),
):
    _require(key)
    result = engine.evidence_card(key, person_id)
    write_audit_event(
        db, action="VIEW_EVIDENCE", result="success",
        user_id=user.id, username=user.username, role=user.role,
        resource_type="person", resource_id=person_id,
        corpus=key, ip=request.client.host if request.client else None,
        user_agent=request.headers.get("user-agent", ""),
    )
    return result


@app.get("/api/{key}/evidence/{person_id}/documents")
def evidence_docs(
    key: str, person_id: str,
    request: Request,
    user: User = Depends(require_role(ACT_VIEW_EVIDENCE_DOCS)),
    db: Session = Depends(get_db),
):
    _require(key)
    ec = engine.evidence_card(key, person_id)
    write_audit_event(
        db, action="VIEW_EVIDENCE_DOCS", result="success",
        user_id=user.id, username=user.username, role=user.role,
        resource_type="person_documents", resource_id=person_id,
        corpus=key, ip=request.client.host if request.client else None,
    )
    return {"documents": ec.get("documents", {}).get("records", []),
            "count": ec.get("documents", {}).get("count", 0)}


# ------------------------------------------------------------------ integrity

@app.get("/api/{key}/integrity")
def integrity(
    key: str,
    user: User = Depends(require_role(ACT_VIEW_INTEGRITY)),
):
    _require(key)
    return engine.tamper_drill(key)


@app.get("/api/{key}/integrity/{record_id}")
def integrity_record(
    key: str, record_id: str,
    user: User = Depends(require_role(ACT_VIEW_INTEGRITY)),
):
    _require(key)
    return engine.tamper_status(key, record_id)


# ------------------------------------------------------------------ search

@app.get("/api/{key}/search")
def search(
    key: str, q: str, limit: int = Query(20, le=100),
    user: User = Depends(require_role(ACT_SEARCH)),
):
    _require(key)
    return engine.search(key, q, limit)


# ------------------------------------------------------------------ ER

@app.get("/api/{key}/er")
def entity_resolution(
    key: str,
    user: User = Depends(require_role(ACT_VIEW_ER)),
):
    _require(key)
    er = engine.build_er(key)
    return {
        "persons": er["persons"],
        "alias_variants": er["alias_variants"],
        "n_collisions": er["n_collisions"],
        "collisions": er["collision_blocks"][:25],
        "phone_owner_count": len(er["phone_owner"]),
    }


# ------------------------------------------------------------------ Neo4j + Atria LLM Graph

@app.get("/api/neo4j/schema")
def neo4j_schema(user: User = Depends(require_role(ACT_VIEW_NEO4J))):
    try:
        return neo_service.get_schema_summary()
    except Exception as e:
        return JSONResponse({"status": "error", "error": str(e)}, status_code=500)


@app.post("/api/neo4j/query")
def neo4j_query(
    payload: dict,
    request: Request,
    user: User = Depends(require_role(ACT_VIEW_NEO4J)),
    db: Session = Depends(get_db),
):
    q = (payload.get("query") or "").strip()
    mode = payload.get("mode", "nl")
    corpus = (payload.get("corpus") or "jhalawar").lower()
    if not q:
        raise HTTPException(400, "Query cannot be empty")
    try:
        if mode == "cypher":
            res = neo_service.run_cypher(q, corpus_key=corpus)
            res["status"] = "success"
            res["source"] = "Direct Cypher"
            res["prompt"] = q
            res["summary"] = neo_service.synthesize_graph_insights(q, res, q, "Direct Cypher")
        else:
            res = neo_service.query_graph_with_nl(q, corpus_key=corpus)
        write_audit_event(
            db, action="NEO4J_QUERY", result="success",
            user_id=user.id, username=user.username, role=user.role,
            corpus=corpus, ip=request.client.host if request.client else None,
            metadata={"mode": mode, "query_length": len(q)},
        )
        return res
    except Exception as e:
        return JSONResponse({"status": "error", "error": str(e)}, status_code=500)


@app.get("/api/neo4j/overview")
def neo4j_overview(user: User = Depends(require_role(ACT_VIEW_NEO4J))):
    try:
        return neo_service.get_cached_overview()
    except Exception as e:
        return JSONResponse({"status": "error", "error": str(e)}, status_code=500)


# ------------------------------------------------------------------ static UI

_DIR = os.path.dirname(os.path.abspath(__file__))

# Mount static asset folders for the new UI
for _sub in ("styles", "components", "data-adapter", "js", "views", "visualizations"):
    _subpath = os.path.join(_DIR, _sub)
    if os.path.exists(_subpath):
        app.mount(f"/{_sub}", StaticFiles(directory=_subpath), name=_sub)

_cesium_path = os.path.join(_DIR, "node_modules", "cesium", "Build", "Cesium")
if os.path.exists(_cesium_path):
    app.mount("/cesium", StaticFiles(directory=_cesium_path), name="cesium")


@app.get("/")
def index():
    p = os.path.join(_DIR, "index.html")
    if os.path.exists(p):
        return FileResponse(p)
    return JSONResponse({"status": "online", "ui": "index.html not found",
                         "api_docs": "/docs"})


if __name__ == "__main__":
    import uvicorn
    uvicorn.run("app:app", host="127.0.0.1", port=8123, reload=False)
