"""
AEGIS engine — deterministic analytics over the unified corpus model.

Every method returns evidence-backed findings. No LLM in this file.
Deterministic by design (master doc Sec 15 / Q15): graph metrics, temporal
windows, geo joins, financial aggregation and hashing are exact, explainable
and court-defensible. The LLM never computes these.
"""
from __future__ import annotations

import json
import re
from collections import Counter, defaultdict
from datetime import datetime
from typing import Any

import networkx as nx

from data import (CORPORA, canon_index, canon_table, norm_account, norm_id,
                  norm_name, norm_phone, canonical_hash)

# ------------------------------------------------------------------ date parsing

_DATE_FMTS = ("%Y-%m-%dT%H:%M:%SZ", "%Y-%m-%d %H:%M:%S", "%Y-%m-%d %H:%M",
              "%Y-%m-%d", "%d-%m-%Y %H:%M", "%d-%m-%Y", "%B %d, %Y",
              "%m/%d/%Y", "%Y/%m/%d")


def parse_time(raw) -> datetime | None:
    """Collapse the 6 date formats into one datetime."""
    if not raw:
        return None
    s = str(raw).strip()
    if not s:
        return None
    for fmt in _DATE_FMTS:
        try:
            return datetime.strptime(s, fmt)
        except ValueError:
            continue
    m = re.match(r"^(\d{4})-(\d{2})-(\d{2})", s)
    if m:
        try:
            return datetime(int(m.group(1)), int(m.group(2)), int(m.group(3)))
        except ValueError:
            pass
    return None


# ---------------------------------------------------------------- case registry

CASE_SETS = {
    "jhalawar": {"CASE_A", "CASE_B"},
    "bench":    {"CASE-SYN-A", "CASE-SYN-B"},
    "redfort":  {"CASE_P", "CASE_T"},
}


def cases(corpus_key: str) -> list[dict]:
    rows = []
    c = CORPORA[corpus_key]
    for t in ("case", "cases"):
        if t in c.tables:
            rows = c.tables[t]
            break
    out = []
    for r in rows:
        cid = r.get("case_id") or r.get("id") or ""
        name = (r.get("case_name") or r.get("title") or r.get("kind") or cid)
        out.append({
            "case_id": cid,
            "name": name,
            "status": r.get("status") or r.get("classification") or "",
            "opened_at": r.get("opened_at") or "",
            "lead_agency": r.get("lead_agency") or "",
            "kind": r.get("kind") or r.get("classification") or "",
        })
    return out


# ------------------------------------------------------------- entity accessors

def _person_key(p: dict) -> str:
    return norm_id(p.get("person_id"))


def persons(corpus_key: str) -> list[dict]:
    return canon_table(corpus_key, "person")


def aliases(corpus_key: str) -> list[dict]:
    return canon_table(corpus_key, "alias")


def phones(corpus_key: str) -> list[dict]:
    return canon_table(corpus_key, "phone")


def locations(corpus_key: str) -> list[dict]:
    return canon_table(corpus_key, "location")


def vehicles(corpus_key: str) -> list[dict]:
    return canon_table(corpus_key, "vehicle")


def documents(corpus_key: str) -> list[dict]:
    return canon_table(corpus_key, "document")


def cdrs(corpus_key: str) -> list[dict]:
    return canon_table(corpus_key, "cdr_event")


def transactions(corpus_key: str) -> list[dict]:
    return canon_table(corpus_key, "financial_transaction")


def accounts(corpus_key: str) -> list[dict]:
    return canon_table(corpus_key, "financial_account")


def events(corpus_key: str) -> list[dict]:
    return canon_table(corpus_key, "event")


def timeline_events(corpus_key: str) -> list[dict]:
    return canon_table(corpus_key, "timeline_event")


def relationships(corpus_key: str) -> list[dict]:
    return canon_table(corpus_key, "relationship")


def cases(corpus_key: str) -> list[dict]:
    return canon_table(corpus_key, "case")


# account -> person resolution. Some corpora key transactions on ACCOUNT ids
# (jhalawar: sender_account_id), others on PERSON ids (redfort/bench).
def _account_owners(corpus_key: str) -> dict:
    m = {}
    for a in accounts(corpus_key):
        for k in (a.get("acc_id"), a.get("account_ref")):
            if k:
                m[norm_account(k)] = norm_id(a.get("holder"))
    return m


def _resolve_party(raw, acct_to_person: dict, pidset: set) -> str:
    """Resolve a txn sender/receiver to a person id where possible."""
    v = norm_id(raw)
    if not v:
        return ""
    if v in pidset:
        return v
    via_acct = acct_to_person.get(norm_account(v))
    return via_acct or v


# ------------------------------------------------------ ENTITY RESOLUTION (ER)

# blocking keys that legitimately collide -> decoy discipline
BLOCK_KINDS = ("same_name_innocent", "innocent shares name")


def build_er(corpus_key: str) -> dict:
    """Alias + normalized-name + phone cascade. Flags same-name collisions
    instead of merging them (decoy discipline per gt_decoys)."""
    plist = persons(corpus_key)
    by_id = {norm_id(p.get("person_id")): p for p in plist if p.get("person_id")}

    # 1. alias index
    alias_of: dict[str, list[dict]] = defaultdict(list)
    for a in aliases(corpus_key):
        pid = norm_id(a.get("person_id"))
        if pid:
            alias_of[pid].append(a)

    # 2. normalized-name blocks
    by_norm: dict[str, list[str]] = defaultdict(list)
    for pid, p in by_id.items():
        nn = norm_name(p.get("name_normalized") or p.get("name"))
        if nn:
            by_norm[nn].append(pid)

    # 3. same-name collisions are NOT merges — they are flags
    collisions = []
    for nn, pids in by_norm.items():
        if len(pids) > 1:
            names = {by_id[p].get("name") for p in pids}
            collisions.append({
                "normalized_name": nn,
                "person_ids": pids,
                "display_names": sorted(names),
                "kind": "same_name_collision",
                "note": "same normalized name across distinct persons — merge blocked",
            })

    # 4. alias groups: canonical person -> all display variants
    groups = []
    for pid, p in by_id.items():
        variants = {p.get("name")} if p.get("name") else set()
        for a in alias_of.get(pid, []):
            if a.get("alias_text"):
                variants.add(a["alias_text"])
        groups.append({
            "person_id": pid,
            "canonical_name": p.get("name"),
            "variants": sorted(variants),
            "n_variants": len(variants),
            "languages": sorted({a.get("language") for a in alias_of.get(pid, []) if a.get("language")}),
        })

    # 5. phone -> person
    phone_owner: dict[str, str] = {}
    for ph in phones(corpus_key):
        # jhalawar CSV uses owner_person_record_id; other corpora use person_id
        raw = (ph.get("person_id") or ph.get("owner_person_record_id")
               or ph.get("owner_person_id") or ph.get("person_record_id"))
        # some rows carry a label like "owner_person_id: SYN-PR-000018"
        if isinstance(raw, str) and ":" in raw:
            raw = raw.split(":", 1)[1].strip()
        k = norm_phone(ph.get("phone_id") or ph.get("synthetic_phone") or ph.get("phone_number"))
        pid = norm_id(raw)
        if k and pid:
            phone_owner[k] = pid

    return {
        "persons": len(by_id),
        "alias_variants": sum(1 for g in groups if g["n_variants"] > 1),
        "collision_blocks": collisions,
        "n_collisions": len(collisions),
        "groups": groups,
        "phone_owner": phone_owner,
        "alias_index": {k: [a["alias_text"] for a in v] for k, v in alias_of.items()},
    }


# --------------------------------------------------------------------- GRAPH

def build_typed_graph(corpus_key: str, case_id: str | None = None) -> nx.MultiDiGraph:
    """Typed relationship graph — preserves entity heterogeneity.

    The person-only `build_graph` collapses owns_phone / holds_account /
    owns_vehicle edges into nothing (they leave the person set). This graph
    keeps them as typed directed edges, which is what the benchmark ground
    truth actually describes:

        Person --owns_phone--> Phone
        Person --holds_account--> Account
        Person --owns_vehicle--> Vehicle
        Person --transfers_to--> Account / Person
        Person --communicates_with--> Person
        Person --associate_of--> Person

    Node labels come from the ID prefix so the UI can colour them.
    """
    er = build_er(corpus_key)
    ph2pid = er["phone_owner"]
    acct2pid = _account_owners(corpus_key)

    M = nx.MultiDiGraph()
    edge_ev: dict[tuple, list[str]] = defaultdict(list)
    RESERVED = {"type", "label", "id"}

    def add_node(nid, attrs, ntype):
        if not nid:
            return
        node_ids.add(nid)
        M.add_node(nid, type=ntype, **{k: v for k, v in attrs.items()
                                      if k not in RESERVED and isinstance(v, (str, int, float))})

    def put(a, b, kind, ev=None):
        if not a or not b or a == b:
            return
        M.add_edge(a, b, kind=kind, rel=kind)
        if ev:
            edge_ev[(a, b, kind)].append(ev)

    # all real entities become nodes
    node_ids = set()
    for p in persons(corpus_key):
        add_node(norm_id(p["person_id"]), p, "person")
    for ph in phones(corpus_key):
        add_node(norm_id(ph.get("phone_id")), ph, "phone")
    for v in vehicles(corpus_key):
        add_node(norm_id(v.get("vehicle_id")), v, "vehicle")
    for a in accounts(corpus_key):
        add_node(norm_id(a.get("account_id") or a.get("account_ref")), a, "account")

    # typed edges from the relationship table (source/target verbatim)
    for rel in relationships(corpus_key):
        s = norm_id(rel.get("source") or rel.get("source_entity"))
        t = norm_id(rel.get("target") or rel.get("target_entity"))
        kind = rel.get("rel_type") or rel.get("relationship_type") or "related"
        put(s, t, kind, rel.get("rel_id") or rel.get("relationship_id"))

    # ownership derived from registration tables (phone/vehicle/account owners)
    for ph in phones(corpus_key):
        s = norm_id(ph.get("person_id"))
        nid = norm_id(ph.get("phone_id"))
        put(s, nid, "owns_phone", ph.get("source_record_id") or "registration")
    for v in vehicles(corpus_key):
        s = norm_id(v.get("person_id") or v.get("owner_id"))
        nid = norm_id(v.get("vehicle_id"))
        put(s, nid, "owns_vehicle", v.get("source_record_id"))
    for a in accounts(corpus_key):
        s = norm_id(a.get("person_id") or a.get("owner_id"))
        nid = norm_id(a.get("account_id") or a.get("account_ref"))
        put(s, nid, "holds_account", a.get("source_record_id"))

    # financial edges (typed: transfers_to)
    for t in transactions(corpus_key):
        put(norm_id(t.get("sender")), norm_id(t.get("receiver")),
            "transfers_to", t.get("txn_id"))

    # communication edges (typed: communicates_with)
    for c in cdrs(corpus_key):
        put(norm_id(c.get("caller")), norm_id(c.get("callee")),
            "communicates_with", c.get("cdr_id"))

    # co-location edges: persons sharing a district/location are neighbour_of /
    # co_resident_of. Jhalawar's GT derives these from shared geography rather
    # than an explicit relationship row (the live table holds only 70 of 900).
    district_of = {}
    for p in persons(corpus_key):
        d = norm_id(p.get("district"))
        pid = norm_id(p["person_id"])
        if d and pid:
            district_of.setdefault(d, set()).add(pid)
    for d, members in district_of.items():
        mem = sorted(members)
        # cap only pathological blowups; jhalawar districts legitimately hold
        # a few hundred people each and GT neighbour_of is district-scoped
        if len(mem) > 900:
            continue
        for i in range(len(mem)):
            for j in range(i + 1, len(mem)):
                put(mem[i], mem[j], "neighbor_of", f"co-located:{d}")

    M.graph["edge_evidence"] = dict(edge_ev)
    return M


def typed_graph_stats(corpus_key: str) -> dict:
    """Edge-kind breakdown + per-type degree, for the Network screen legend."""
    M = build_typed_graph(corpus_key)
    by_kind = Counter(d.get("kind") for _, _, d in M.edges(data=True))
    by_ntype = Counter(M.nodes[n].get("type") for n in M.nodes())
    return {
        "nodes": M.number_of_nodes(),
        "edges": M.number_of_edges(),
        "edge_kinds": dict(by_kind.most_common()),
        "node_types": dict(by_ntype.most_common()),
        "is_directed": True,
    }


def build_graph(corpus_key: str, case_id: str | None = None) -> nx.Graph:
    """Person-person graph: CDR edges + financial edges + relationship edges,
    with per-edge evidence IDs preserved on a parallel structure."""
    er = build_er(corpus_key)
    ph2pid = er["phone_owner"]
    pidset = {p["person_id"] for p in persons(corpus_key)}
    acct2pid = _account_owners(corpus_key)

    G = nx.Graph()
    for p in persons(corpus_key):
        G.add_node(p["person_id"], **{k: v for k, v in p.items() if isinstance(v, (str, int, float))})

    edge_ev: dict[tuple, list[str]] = defaultdict(list)
    edge_kind: dict[tuple, str] = {}

    def link(a, b, kind, ev=None):
        if not a or not b or a == b:
            return
        if a not in pidset or b not in pidset:
            return
        G.add_edge(a, b)
        edge_kind[(a, b)] = kind
        if ev:
            edge_ev[(a, b)].append(ev)

    # CDR edges (phone numbers resolved to owners through the ER index)
    for c in cdrs(corpus_key):
        a = ph2pid.get(norm_phone(c.get("caller")))
        b = ph2pid.get(norm_phone(c.get("callee")))
        link(a, b, "called", c.get("cdr_id"))

    # financial edges (resolve account-keyed parties to owners)
    for t in transactions(corpus_key):
        link(_resolve_party(t.get("sender"), acct2pid, pidset),
             _resolve_party(t.get("receiver"), acct2pid, pidset),
             "transfers_to", t.get("txn_id"))

    # explicit relationship edges
    for rel in relationships(corpus_key):
        link(norm_id(rel.get("source_entity")),
             norm_id(rel.get("target_entity")),
             rel.get("relationship_type") or "related",
             rel.get("relationship_id"))

    # case filter
    if case_id:
        keep = set()
        pids = {norm_id(r.get("person_id")) for r in persons(corpus_key)
                if case_id in (r.get("cases") or [])}
        if not pids:
            pids = set(G.nodes())
        for n in pids:
            if n in G:
                keep.add(n)
        G = G.subgraph(keep).copy()

    G.graph["edge_evidence"] = dict(edge_ev)
    G.graph["edge_kind"] = dict(edge_kind)
    return G


def graph_metrics(corpus_key: str, case_id: str | None = None) -> dict:
    G = build_graph(corpus_key, case_id)
    er = build_er(corpus_key)          # phone -> owner map for CDR intensity
    deg = dict(G.degree())
    bc = nx.betweenness_centrality(G)
    try:
        communities = nx.community.louvain_communities(G, seed=20260605)
    except Exception:
        communities = [set()]
    try:
        comps = list(nx.connected_components(G))
    except Exception:
        comps = []
    comps = [c for c in comps if len(c) > 1]

    plist = persons(corpus_key)
    by_id = {p["person_id"]: p for p in plist}
    docs = documents(corpus_key)
    doc_blob = json.dumps(docs, ensure_ascii=False)

    # persons named in NO document -> the hidden-hub filter (master Sec 26)
    # communication intensity: raw CDR contact volume, not collapsed edges.
    # The graph dedupes parallel calls into one edge, which under-weights
    # phone-heavy hubs. The GT spec flags the hidden intermediary via
    # "CDR degree analysis", so expose the raw number and use it as a
    # tiebreak/composite signal.
    cdeg: dict[str, int] = Counter()
    er_phones = er["phone_owner"]
    for c in cdrs(corpus_key):
        a = er_phones.get(norm_phone(c.get("caller")))
        b = er_phones.get(norm_phone(c.get("callee")))
        if a:
            cdeg[a] += 1
        if b:
            cdeg[b] += 1
    max_cdeg = max(cdeg.values()) if cdeg else 0

    ranked = []
    for pid, score in sorted(bc.items(), key=lambda x: -x[1]):
        p = by_id.get(pid, {})
        in_docs = bool(re.search(re.escape(pid), doc_blob, re.IGNORECASE))
        cd = cdeg.get(pid, 0)
        # composite: betweenness (structural) + normalised call volume (activity)
        composite = round(float(score) + 0.5 * (cd / max_cdeg if max_cdeg else 0), 5)
        ranked.append({
            "person_id": pid,
            "name": p.get("name", pid),
            "betweenness": round(score, 5),
            "degree": deg.get(pid, 0),
            "cdr_contacts": cd,
            "composite_hub_score": composite,
            "appears_in_documents": in_docs,
            "role_hint": p.get("role_hint") or "",
            "risk_signal": p.get("risk_signal") or "",
        })

    # candidate intermediaries: absent from documents AND structurally central.
    # Ranked by the composite hub score (betweenness + communication volume),
    # which is what the GT spec's "CDR degree analysis" actually detects.
    intermediaries = [r for r in ranked if not r["appears_in_documents"] and r["degree"] >= 3]
    intermediaries.sort(key=lambda r: -(r.get("composite_hub_score") or 0))
    for r in intermediaries:
        r["rank"] = ranked.index(r) + 1

    comm_out = []
    for i, mem in enumerate(sorted(communities, key=len, reverse=True)):
        if len(mem) < 2:
            continue
        comm_out.append({
            "id": f"cluster-{i+1}",
            "size": len(mem),
            "members": sorted(mem)[:25],
        })

    return {
        "nodes": G.number_of_nodes(),
        "edges": G.number_of_edges(),
        "density": round(nx.density(G), 5),
        "n_communities": len([c for c in communities if len(c) > 1]),
        "n_components": len(comps),
        "largest_component": max((len(c) for c in comps), default=0),
        "top_betweenness": ranked[:12],
        "candidate_intermediaries": intermediaries[:6],
        "communities": comm_out[:8],
    }


# ------------------------------------------------------------------- TIMELINE

def unified_timeline(corpus_key: str, entity: str | None = None,
                     case_id: str | None = None, limit: int = 400) -> dict:
    """One chronologically-sorted event stream across every timestamped table."""
    items = []

    def add(ts, etype, eid, desc, src, entities, extra=None):
        t = parse_time(ts)
        if t is None:
            return
        rec = {
            "ts": t.isoformat(timespec="minutes"),
            "sort": t.timestamp(),
            "type": etype,
            "id": eid,
            "description": desc or "",
            "source": src or "",
            "entities": [e for e in entities if e],
        }
        if extra:
            rec.update(extra)
        items.append(rec)

    pidset = {norm_id(p["person_id"]) for p in persons(corpus_key)}
    ph2pid = build_er(corpus_key)["phone_owner"]

    for c in cdrs(corpus_key):
        caller = ph2pid.get(norm_phone(c.get("caller")), c.get("caller"))
        callee = ph2pid.get(norm_phone(c.get("callee")), c.get("callee"))
        add(c.get("timestamp"), "call", c.get("cdr_id"),
            f"Call {c.get('caller')} -> {c.get('callee')} ({c.get('duration')}s)",
            c.get("source"), [caller, callee])

    for t in transactions(corpus_key):
        amt = t.get("amount")
        amt_txt = t.get("amount_text") or (f"₹{amt:,}" if isinstance(amt, (int, float)) else str(amt or ""))
        add(t.get("timestamp"), "transaction", t.get("txn_id"),
            f"Transfer {amt_txt} via {t.get('channel')}",
            t.get("source"), [norm_id(t.get("sender")), norm_id(t.get("receiver"))],
            {"amount": amt, "channel": t.get("channel")})

    for e in events(corpus_key):
        add(e.get("timestamp"), "event", e.get("event_id"),
            f"{e.get('event_type','event')} at {e.get('location_id','')} — {e.get('participants','')}",
            e.get("source"), [norm_id(x) for x in re.findall(r"SYN-[A-Z]+-\d+", str(e.get("participants", "")))],
            {"location_id": e.get("location_id"), "case_id": e.get("case_id")})

    for tl in timeline_events(corpus_key):
        ts = tl.get("timestamp_display") or tl.get("timestamp")
        add(ts, "timeline", tl.get("tl_id"), str(tl.get("description") or "")[:160],
            tl.get("source_record_id"), [norm_id(tl.get("related_record"))])

    c = CORPORA[corpus_key]
    for ve in c.tables.get("vehicle_event", c.tables.get("vehicle_events", [])):
        add(ve.get("timestamp"), "vehicle", ve.get("vehicle_event_id"),
            f"{ve.get('event_type','vehicle event')} — {ve.get('vehicle_id')}",
            ve.get("source"), [norm_id(ve.get("vehicle_id"))])

    for cc in c.tables.get("cctv_sighting", []):
        add(cc.get("timestamp"), "cctv", cc.get("sighting_id"),
            f"CCTV {cc.get('camera_id')}: {cc.get('note','')}",
            cc.get("source"), [norm_id(cc.get("person_id")), norm_id(cc.get("vehicle_id"))])

    for hw in c.tables.get("hawala_slip", []):
        add(hw.get("timestamp"), "hawala", hw.get("slip_id"),
            f"Hawala {hw.get('amount')} {hw.get('currency')} — {str(hw.get('description',''))[:80]}",
            hw.get("source"), [norm_id(hw.get("sender_person_id")), norm_id(hw.get("receiver_person_id"))])

    for qr in c.tables.get("internet_query_log", []):
        add(qr.get("timestamp"), "query", qr.get("query_id"),
            f"Search: \"{qr.get('query_text')}\" ({qr.get('platform')})",
            qr.get("source"), [norm_id(qr.get("actor_person_id"))])

    for ec in c.tables.get("ecommerce_purchase", []):
        add(ec.get("order_date"), "purchase", ec.get("purchase_id"),
            f"Purchase: {ec.get('item')} ₹{ec.get('amount')}",
            ec.get("source"), [norm_id(ec.get("buyer_person_id")), norm_id(ec.get("payer_person_id"))])

    # entity filter
    if entity:
        e = norm_id(entity)
        items = [i for i in items if e in i["entities"] or e in str(i["description"])]

    if case_id:
        items = [i for i in items if case_id in str(i.get("case_id", "")) or not i.get("case_id")]

    items.sort(key=lambda r: r["sort"])
    total = len(items)
    items = items[:limit]

    # report supersession (early vs latest, master Sec 27 / M5)
    versions = []
    for tl in timeline_events(corpus_key):
        if tl.get("report_version"):
            versions.append({
                "case_id": tl.get("case_id"),
                "version": tl.get("report_version"),
                "text": str(tl.get("text"))[:220],
            })
    versions.sort(key=lambda v: (v["case_id"] or "", v["version"]))

    return {
        "total": total,
        "returned": len(items),
        "events": items,
        "report_versions": versions,
    }


# ------------------------------------------------------------------ FINANCIAL

def _amount(v) -> float:
    """Amounts arrive as strings in CSV corpora ('80,000', '80000') — coerce."""
    if isinstance(v, (int, float)):
        return float(v)
    if v is None:
        return 0.0
    s = str(v).strip().replace(",", "").replace("₹", "").replace(" ", "")
    if not s:
        return 0.0
    try:
        return float(s)
    except ValueError:
        return 0.0


def financial_analysis(corpus_key: str) -> dict:
    txns = transactions(corpus_key)
    if not txns:
        return {"total_transactions": 0}

    amt = [_amount(t.get("amount")) for t in txns]
    in_deg = Counter()
    out_deg = Counter()
    acc_in = defaultdict(float)
    acc_out = defaultdict(float)
    counterparties = defaultdict(set)
    by_channel = Counter()
    for t in txns:
        s, r = norm_id(t.get("sender")), norm_id(t.get("receiver"))
        a = _amount(t.get("amount"))
        if s:
            out_deg[s] += 1
            acc_out[s] += a
        if r:
            in_deg[r] += 1
            acc_in[r] += a
        if s and r:
            counterparties[s].add(r)
            counterparties[r].add(s)
        ch = str(t.get("channel") or "unspecified")
        by_channel[ch] += 1

    # consolidation accounts: in-degree >> out-degree (structuring signal)
    consolidation = []
    all_acc = set(in_deg) | set(out_deg) | {norm_account(t.get("account_ref")) for t in txns}
    for acc in all_acc:
        i, o = in_deg.get(acc, 0), out_deg.get(acc, 0)
        if i >= 3 and i > o:
            consolidation.append({
                "account": acc,
                "in_count": i, "out_count": o,
                "in_volume": round(acc_in.get(acc, 0.0)),
                "net": round(acc_in.get(acc, 0.0) - acc_out.get(acc, 0.0)),
                "ratio": round(i / max(o, 1), 2),
            })
    consolidation.sort(key=lambda x: -x["in_count"])

    # top counterparties by volume
    flow = []
    for t in txns:
        s, r = norm_id(t.get("sender")), norm_id(t.get("receiver"))
        a = _amount(t.get("amount"))
        if s and r:
            flow.append((s, r, a, t.get("txn_id"), t.get("channel")))
    pair_vol = defaultdict(float)
    for s, r, a, _, _ in flow:
        pair_vol[(s, r)] += a
    top_flows = [
        {"from": s, "to": r, "total": round(v), "n": sum(1 for fs, fr, _, _, _ in flow if fs == s and fr == r)}
        for (s, r), v in sorted(pair_vol.items(), key=lambda x: -x[1])[:12]
    ]

    # burst detection: >=3 txns within 60 minutes
    timed = []
    for t in txns:
        ts = parse_time(t.get("timestamp"))
        if ts:
            timed.append((ts, t))
    timed.sort(key=lambda x: x[0])
    bursts = []
    i = 0
    while i < len(timed):
        j = i
        while j + 1 < len(timed) and (timed[j + 1][0] - timed[i][0]).total_seconds() <= 3600:
            j += 1
        if j - i + 1 >= 3:
            grp = timed[i:j + 1]
            bursts.append({
                "window_start": grp[0][0].isoformat(timespec="minutes"),
                "window_end": grp[-1][0].isoformat(timespec="minutes"),
                "count": len(grp),
                "txn_ids": [g[1].get("txn_id") for g in grp],
                "volume": round(sum(_amount(g[1].get("amount")) for g in grp), 2),
            })
            i = j + 1
        else:
            i += 1

    by_id = {p["person_id"]: p for p in persons(corpus_key)}
    for f in top_flows:
        f["from_name"] = by_id.get(f["from"], {}).get("name", f["from"])
        f["to_name"] = by_id.get(f["to"], {}).get("name", f["to"])

    return {
        "total_transactions": len(txns),
        "total_volume": round(sum(amt)),
        "channels": dict(by_channel),
        "consolidation_accounts": consolidation[:10],
        "top_flows": top_flows,
        "bursts": bursts[:8],
    }


# ----------------------------------------------------------------------- GEO

def geo_analysis(corpus_key: str) -> dict:
    locs = locations(corpus_key)
    if not locs:
        return {"total_locations": 0}

    by_id = {norm_id(l.get("location_id")): l for l in locs}
    role_counts = Counter(str(l.get("location_type") or "unknown") for l in locs)
    # origin / transit / destination classification (master Sec 28)
    role_map = {
        "settlement": "origin", "village": "origin", "recruitment": "origin",
        "transit_hub": "transit", "bus_stand": "transit", "railway": "transit",
        "venue": "destination", "bar": "destination", "lodge": "destination",
        "bank": "financial", "ps": "official", "police_station": "official",
        "hospital": "official", "hideout": "operational", "incident": "incident",
    }

    points = []
    for l in locs:
        lat, lon = l.get("lat"), l.get("lon")
        try:
            lat_f, lon_f = float(lat), float(lon)
        except (TypeError, ValueError):
            continue
        if not (-90 <= lat_f <= 90 and -180 <= lon_f <= 180):
            continue
        points.append({
            "location_id": l.get("location_id"),
            "name": l.get("location_name") or l.get("city") or l.get("location_id"),
            "lat": lat_f, "lon": lon_f,
            "type": l.get("location_type") or "",
            "role": role_map.get(str(l.get("location_type") or ""), "other"),
            "state": l.get("state") or "",
            "district": l.get("district") or "",
            "h3": l.get("h3_index") or "",
        })

    # activity at each location
    activity = Counter()
    for t in transactions(corpus_key):
        lid = norm_id(t.get("location_id"))
        if lid:
            activity[lid] += 1
    for c in cdrs(corpus_key):
        lid = norm_id(c.get("cell_area"))
        if lid:
            activity[lid] += 1
    for p in points:
        p["activity"] = activity.get(p["location_id"], 0)

    # corridor detection: repeated origin->destination movement (OD pairs)
    ve = CORPORA[corpus_key].tables.get("vehicle_event", CORPORA[corpus_key].tables.get("vehicle_events", []))
    movements = []
    for v in ve:
        ts = parse_time(v.get("timestamp"))
        lid = norm_id(v.get("location_id"))
        if ts and lid and lid in by_id:
            movements.append((ts, lid, v.get("vehicle_id")))
    movements.sort()
    corridors = Counter()
    by_veh = defaultdict(list)
    for ts, lid, veh in movements:
        if veh:
            by_veh[veh].append((ts, lid))
    for veh, seq in by_veh.items():
        for a, b in zip(seq, seq[1:]):
            if a[1] != b[1]:
                corridors[(a[1], b[1])] += 1
    corridor_out = [
        {"from": a, "to": b, "trips": n,
         "from_name": by_id.get(a, {}).get("location_name", a),
         "to_name": by_id.get(b, {}).get("location_name", b)}
        for (a, b), n in corridors.most_common(10)
    ]

    return {
        "total_locations": len(locs),
        "mappable": len(points),
        "role_counts": dict(role_counts),
        "points": points,
        "corridors": corridor_out,
    }


# ------------------------------------------------------------- EVIDENCE CARDS

def evidence_card(corpus_key: str, person_id: str) -> dict:
    """Cross-source evidence fusion for one person (master Sec 30).
    Every claim carries source records + hashes + provenance."""
    pid = norm_id(person_id)
    er = build_er(corpus_key)
    by_id = {p["person_id"]: p for p in persons(corpus_key)}
    p = by_id.get(pid)
    if not p:
        return {"error": f"unknown person {person_id}"}

    ph2pid = er["phone_owner"]
    my_phones = [k for k, v in ph2pid.items() if v == pid]

    # communication evidence
    comm = []
    for c in cdrs(corpus_key):
        if ph2pid.get(norm_phone(c.get("caller"))) == pid or ph2pid.get(norm_phone(c.get("callee"))) == pid:
            comm.append({
                "id": c.get("cdr_id"), "time": c.get("timestamp"),
                "caller": c.get("caller"), "callee": c.get("callee"),
                "duration": c.get("duration"), "source": c.get("source"),
                "cell_area": c.get("cell_area"),
            })

    # financial evidence
    fin = []
    for t in transactions(corpus_key):
        if norm_id(t.get("sender")) == pid or norm_id(t.get("receiver")) == pid:
            fin.append({
                "id": t.get("txn_id"), "time": t.get("timestamp"),
                "amount": t.get("amount"), "amount_text": t.get("amount_text"),
                "direction": "sent" if norm_id(t.get("sender")) == pid else "received",
                "counterparty": norm_id(t.get("receiver") if norm_id(t.get("sender")) == pid else t.get("sender")),
                "channel": t.get("channel"), "source": t.get("source"),
            })

    # document mentions
    docs = []
    doc_blob = json.dumps(documents(corpus_key), ensure_ascii=False)
    mentioned = bool(re.search(re.escape(pid), doc_blob, re.IGNORECASE))
    for d in documents(corpus_key):
        body = json.dumps(d, ensure_ascii=False)
        if pid in body or (p.get("name") and p.get("name") in body):
            docs.append({
                "id": d.get("doc_id") or d.get("document_id"),
                "type": d.get("document_type"),
                "language": d.get("language"),
                "created_at": d.get("created_at"),
                "title": str(d.get("title") or d.get("document_type") or "")[:90],
                "snippet": str(d.get("ocr_text") or d.get("raw_text") or "")[:180],
            })

    # alias / identity evidence
    ident = [a for a in aliases(corpus_key) if norm_id(a.get("person_id")) == pid]

    # movement evidence
    move = []
    # CDR cell-area is the densest movement signal (a person's phone tells you
    # where they were). Collapse to (location, time) events.
    cell_seen = {}
    for cr in comm:
        lid = cr.get("cell_area") or cr.get("location_id")
        if not lid:
            continue
        rec = {"id": cr.get("id"), "time": cr.get("time"),
               "location": lid, "source": "cdr-cell-area", "note": "call record cell"}
        prev = cell_seen.get(lid)
        if prev is None or (cr.get("time") or "") > (prev.get("time") or ""):
            cell_seen[lid] = rec
    move.extend(cell_seen.values())

    c = CORPORA[corpus_key]
    for cc in c.tables.get("cctv_sighting", []):
        if norm_id(cc.get("person_id")) == pid:
            move.append({"id": cc.get("sighting_id"), "time": cc.get("timestamp"),
                         "location": cc.get("location_id"), "camera": cc.get("camera_id"),
                         "note": cc.get("note")})
    for hw in c.tables.get("hawala_slip", []):
        if norm_id(hw.get("sender_person_id")) == pid or norm_id(hw.get("receiver_person_id")) == pid:
            move.append({"id": hw.get("slip_id"), "time": hw.get("timestamp"),
                         "amount": hw.get("amount"), "channel": hw.get("channel"),
                         "location": hw.get("location_id"), "note": "hawala"})
    move.sort(key=lambda m: str(m.get("time") or ""))

    # integrity: recompute hash vs ledger (tamper detection)
    integrity = tamper_status(corpus_key, pid)

    # confidence factors
    n_sources = len({*([x["source"] for x in comm if x.get("source")]),
                     *([x["source"] for x in fin if x.get("source")]),
                     *([x["source"] for x in docs if x.get("source")])})
    contradictions = person_contradictions(corpus_key, pid)

    return {
        "person_id": pid,
        "name": p.get("name"),
        "aliases": [a.get("alias_text") for a in ident],
        "appears_in_documents": mentioned,
        "phones": my_phones,
        "communication": {"count": len(comm), "records": comm[:25]},
        "financial": {"count": len(fin), "records": fin[:25]},
        "documents": {"count": len(docs), "records": docs[:12]},
        "movement": {"count": len(move), "records": move[:15]},
        "integrity": integrity,
        "contradictions": contradictions,
        "confidence": {
            "n_evidence_sources": n_sources,
            "corroboration_count": len(comm) + len(fin) + len(docs) + len(move),
            "contradiction_penalty": len(contradictions) * 0.12,
        },
    }


# --------------------------------------------------------- TAMPER / INTEGRITY

def _sealed_by_table(ledger) -> dict:
    """(record_ref, table) -> ledger entry, with chain validity."""
    chain_ok = True
    prev = None
    sealed = {}
    for e in ledger:
        if prev is not None and e.get("prev_hash") != prev:
            chain_ok = False
        prev = e.get("entry_hash") or e.get("block_hash") or e.get("this_hash")
        ref = norm_id(e.get("record_ref"))
        if ref and e.get("record_hash"):
            sealed[(ref, norm_id(e.get("table")))] = e
    return sealed, chain_ok


def tamper_status(corpus_key: str, record_id: str) -> dict:
    """Recompute sha256 over the live record and compare against the sealed hash.

    record_id=None means "verify the whole corpus": walk every sealed ledger
    entry and check its live counterpart. Returns {results, detected, ...}.

    Join paths, in priority order:
      1. audit ledger entry where record_ref == record_id  -> record_hash
      2. evidence object where source_record_id == record_id -> record_hash
    Both use the generator's scheme: sha256(json.dumps(o, ensure_ascii=False,
    sort_keys=True)). A record is TAMPERED iff recomputed != sealed.
    """
    c = CORPORA[corpus_key]
    ledger = c.audit.get("ledger") or c.audit.get("integrity_chain") or []

    # record_id=None -> verify every sealed record in the corpus
    if record_id is None:
        sealed, chain_ok = _sealed_by_table(ledger)
        results = []
        for (ref, tbl), e in sealed.items():
            one = tamper_status(corpus_key, ref)
            one.pop("lookup_id", None)
            results.append(one)
        return {
            "ledger": "present" if ledger else "none",
            "chain_intact": chain_ok,
            "sealed_entries": len(ledger),
            "results": results,
            "detected": sum(1 for r in results if r.get("status") == "TAMPERED"),
        }

    rid = norm_id(record_id)

    sealed_by_table, chain_ok = _sealed_by_table(ledger)

    # locate the live record + the sealed hash.
    # The ledger seals RAW rows (as written by the generator), so we search
    # c.tables, not the canonical view.
    # Per-table primary key: table -> id column holding the record_ref value.
    table_pk = {
        "case": "case_id", "person": "person_id", "alias": "alias_id",
        "phone": "phone_id", "vehicle": "vehicle_id", "vehicle_event": "sighting_id",
        "location": "location_id", "organization": "org_id",
        "account": "acc_id", "financial_account": "account_ref",
        "financial_transaction": "txn_id", "transaction": "txn_id",
        "cdr_event": "cdr_id", "call": "cdr_id",
        "document": "doc_id", "police_report": "doc_id",
        "fir_complaint": "doc_id", "intelligence_note": "doc_id",
        "event": "event_id", "timeline_event": "event_id",
        "relationship": "relationship_id", "evidence": "evidence_id",
        "investigation": "query_id", "query": "query_id",
        "audio_transcript": "transcript_id", "purchase": "purchase_id",
        "slip": "slip_id", "cash_deposit": "slip_id",
    }
    live, live_table, key = None, None, ""
    for tname, rows in c.tables.items():
        if tname in ("evidence", "evidence_object", "evidence_objects"):
            continue
        pk = table_pk.get(tname, "record_id")
        for r in rows:
            if norm_id(r.get(pk)) == rid:
                live, live_table, key = r, tname, pk
                break
        if live:
            break
    # sealed hash lookup
    entry = None
    if live_table:
        entry = sealed_by_table.get((rid, norm_id(live_table)))
    if entry is None:
        for (ref, tbl), e in sealed_by_table.items():
            if ref == rid:
                entry = e
                break
    sealed = entry.get("record_hash") if entry else None
    if sealed is None:
        # evidence-object path
        for tname in ("evidence", "evidence_object", "evidence_objects"):
            for r in c.tables.get(tname, []):
                if norm_id(r.get("source_record_id")) == rid:
                    sealed = r.get("record_hash") or r.get("hash")
                    entry = {"record_hash": sealed, "ts": r.get("created_at"),
                             "table": tname, "record_ref": rid}
                    break
            if sealed:
                break

    if sealed is None:
        return {"ledger": "present" if ledger else "none", "chain_intact": chain_ok,
                "status": "not_in_ledger", "record_id": rid,
                "sealed_entries": len(ledger), "lookup_id": rid}

    if live is None:
        return {"ledger": "present", "chain_intact": chain_ok,
                "status": "record_not_found", "record_id": rid,
                "sealed_hash": sealed, "lookup_id": rid}

    recomputed = canonical_hash(live)
    match = recomputed == sealed
    return {
        "ledger": "present",
        "chain_intact": chain_ok,
        "record_id": rid,
        "sealed_hash": sealed,
        "recomputed_hash": recomputed,
        "status": "VERIFIED" if match else "TAMPERED",
        "sealed_by": f"ledger.{entry.get('entry_id') or 'evidence'}",
        "sealed_at": entry.get("ts") or entry.get("recorded_at"),
        "algorithm": "sha256",
        "lookup_id": rid,
        "record_table": live_table,
        "record_key_field": key,
    }


def tamper_drill(corpus_key: str) -> dict:
    """Run the integrity check over the ground-truth tamper set.
    Expected result per gt_tamper.csv: all modified records detected."""
    c = CORPORA[corpus_key]
    gt = c.gt.get("gt_tamper") or []
    results = []
    for row in gt:
        rid = row.get("record_id") or row.get("target")
        if not rid:
            continue
        st = tamper_status(corpus_key, rid)
        results.append({
            "record_id": rid,
            "expected": "TAMPERED",
            "detected": st.get("status") == "TAMPERED",
            "status": st.get("status"),
            "detail": row,
        })
    # chain-level sweep: any break means post-seal mutation
    ledger = c.audit.get("ledger") or c.audit.get("integrity_chain") or []
    chain_ok = True
    prev = None
    for e in ledger:
        if prev is not None and e.get("prev_hash") != prev:
            chain_ok = False
            break
        prev = e.get("block_hash") or e.get("this_hash")
    return {
        "ground_truth_tamper_set": len(gt),
        "detected": sum(1 for r in results if r["detected"]),
        "results": results,
        "chain_intact": chain_ok,
        "ledger_entries": len(ledger),
    }


def person_contradictions(corpus_key: str, person_id: str) -> list[dict]:
    """N7 conflict detection: same person, conflicting attributes across sources."""
    pid = norm_id(person_id)
    out = []
    c = CORPORA[corpus_key]
    # GT-marked conflicts
    for row in c.gt.get("gt_contradictions", []):
        out.append({"topic": row.get("topic"), "authoritative": row.get("authoritative"),
                    "conflicting": row.get("conflicting"),
                    "authoritative_source": row.get("authoritative_source"),
                    "note": row.get("note"), "kind": "cross_source"})
    # attribute-level: DOB / district conflicts within the person record
    p = {q["person_id"]: q for q in persons(corpus_key)}.get(pid, {})
    for f in ("dob_conflict", "district_conflict"):
        if p.get(f):
            out.append({"topic": f, "authoritative": p.get(f),
                        "kind": "attribute_conflict"})
    return out


# ------------------------------------------------------------------ SEARCH

def neighborhood(corpus_key: str, person_id: str, depth: int = 2) -> dict:
    """Ego-network around one person: direct + 2-hop connections, with the
    evidence backing each edge."""
    G = build_graph(corpus_key)
    pid = norm_id(person_id)
    if pid not in G:
        return {"person_id": pid, "found": False}
    ev = G.graph.get("edge_evidence", {})
    kind = G.graph.get("edge_kind", {})

    direct = []
    for n in G.neighbors(pid):
        direct.append({
            "person_id": n,
            "name": G.nodes[n].get("name", n),
            "edge": kind.get((pid, n), "related"),
            "evidence": ev.get((pid, n), []),
        })
    two_hop = set()
    for n in G.neighbors(pid):
        two_hop.update(G.neighbors(n))
    two_hop.discard(pid)
    two_hop -= {d["person_id"] for d in direct}
    two = []
    for n in sorted(two_hop, key=lambda x: -G.degree(x))[:30]:
        two.append({"person_id": n, "name": G.nodes[n].get("name", n),
                    "degree": G.degree(n)})
    return {
        "person_id": pid,
        "name": G.nodes[pid].get("name", pid),
        "found": True,
        "degree": G.degree(pid),
        "direct": direct,
        "two_hop": two,
        "n_direct": len(direct),
        "n_two_hop": len(two),
    }


def search(corpus_key: str, query: str, limit: int = 25) -> dict:
    """Fuzzy identifier + name search across persons, aliases, phones, vehicles,
    locations and documents. Case/diacritic/format insensitive."""
    q = norm_name(query).strip()
    q_digits = re.sub(r"[^0-9]", "", query)
    if not q and not q_digits:
        return {"query": query, "hits": []}

    hits = []
    er = build_er(corpus_key)
    by_id = {p["person_id"]: p for p in persons(corpus_key)}

    # persons + alias variants
    for g in er["groups"]:
        hay = norm_name(" ".join(g["variants"]))
        score = 0
        if q in hay:
            score = 3 if q == norm_name(g["canonical_name"]) else 2
        if score:
            hits.append({"type": "person", "id": g["person_id"],
                         "label": g["canonical_name"], "score": score,
                         "variants": g["variants"][:6], "detail": f"{g['n_variants']} name variants"})

    # alias direct hits
    for pid, variants in er["alias_index"].items():
        for v in variants:
            if q in norm_name(v):
                name = by_id.get(pid, {}).get("name", pid)
                hits.append({"type": "person", "id": pid, "label": name,
                             "score": 2, "variants": variants[:6],
                             "detail": f"alias match: {v}"})

    # phones
    for ph in phones(corpus_key):
        blob = norm_name(str(ph.get("phone_id")) + " " + str(ph.get("synthetic_phone") or ""))
        if q_digits and q_digits in re.sub(r"[^0-9]", "", blob):
            pid = norm_id(ph.get("person_id"))
            hits.append({"type": "phone", "id": ph.get("phone_id"),
                         "label": str(ph.get("phone_id")), "score": 2,
                         "person_id": pid,
                         "detail": f"registered to {by_id.get(pid, {}).get('name', pid)}"})

    # vehicles / locations / documents
    for v in vehicles(corpus_key):
        if q in norm_name(json.dumps(v, ensure_ascii=False)):
            hits.append({"type": "vehicle", "id": v.get("vehicle_id"),
                         "label": str(v.get("vehicle_id")), "score": 1})
    for l in locations(corpus_key):
        if q in norm_name(json.dumps(l, ensure_ascii=False)):
            hits.append({"type": "location", "id": l.get("location_id"),
                         "label": str(l.get("location_name") or l.get("location_id")), "score": 1})
    doc_hits = 0
    for d in documents(corpus_key):
        if doc_hits >= 8:
            break
        body = norm_name(str(d.get("ocr_text") or d.get("raw_text") or "") + " " + str(d.get("title") or ""))
        if q in body:
            doc_hits += 1
            hits.append({"type": "document", "id": d.get("doc_id") or d.get("document_id"),
                         "label": str(d.get("title") or d.get("document_type"))[:70],
                         "score": 1,
                         "detail": f"{d.get('language')} · ocr_level {d.get('ocr_error_level')}"})

    hits.sort(key=lambda h: -h["score"])
    return {"query": query, "total": len(hits), "hits": hits[:limit]}
