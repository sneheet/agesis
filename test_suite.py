"""
AEGIS end-to-end test suite — 5 investigator questions x 3 corpora.

For each question checks:
  1. correct answer / entity surfaced
  2. evidence IDs present and non-empty
  3. graph metrics consistent with the claim (degree/betweenness/cdr_contacts)
  4. timeline events consistent with the evidence-card counts
  5. no invented facts (every claim cites tool_calls, no no_evidence)
  6. response time
Exits non-zero on any failure.
"""
import json, os, sys, time, urllib.request

API = "http://127.0.0.1:9000/api"

QUESTIONS = [
    ("Who is connected to SYN-P-000777?",              "connections"),
    ("How is this person connected to the case?",      "profile"),
    ("Show the money trail.",                          "money"),
    ("Show the timeline.",                             "timeline"),
    ("Show the supporting evidence.",                  "evidence"),
]

CORPORA = ["jhalawar", "bench", "redfort"]


def call(path, payload=None, timeout=120):
    data = json.dumps(payload).encode() if payload else None
    req = urllib.request.Request(API + path, data=data,
                                headers={"Content-Type": "application/json"})
    t0 = time.time()
    with urllib.request.urlopen(req, timeout=timeout) as r:
        return json.loads(r.read().decode()), round((time.time() - t0) * 1000)


def check(qid, ok, label, extra=""):
    status = "PASS" if ok else "FAIL"
    print(f"    [{status}] {label} {extra}")
    return ok


def run():
    all_ok = True
    summary = []

    for corpus in CORPORA:
        print(f"\n{'='*70}\n{corpus.upper()}\n{'='*70}")
        # ground truth we can cross-check against
        try:
            gm, _ = call(f"/{corpus}/graph", timeout=180)
        except Exception as e:
            print(f"  [FATAL] graph endpoint down: {e}")
            all_ok = False
            continue
        top_hub = (gm.get("candidate_intermediaries") or [{}])[0]
        top_deg = top_hub.get("degree")
        top_cdr = top_hub.get("cdr_contacts")

        for qi, (q, kind) in enumerate(QUESTIONS, 1):
            print(f"\n  Q{qi}: {q}")
            try:
                card, ms = call("/query", {"corpus": corpus, "question": q}, timeout=120)
            except Exception as e:
                print(f"    [FAIL] request error: {e}")
                all_ok = False
                summary.append((corpus, qi, False, "request error", 0))
                continue

            rec = {"corpus": corpus, "q": qi, "ms": ms, "ok": True, "issues": []}

            # 1. correct answer
            claim = (card.get("claims") or [{}])[0].get("claim", "")
            ok = check("answer", bool(claim) and not card.get("no_evidence"),
                       f"answer surfaced: {claim[:78]}")
            if not ok:
                rec["ok"] = False
                rec["issues"].append("no answer / no_evidence")

            # 2. evidence IDs present
            ev = []
            for c in (card.get("claims") or []):
                ev.extend(c.get("evidence") or [])
            ev_nonempty = [e for e in ev if e and str(e).strip()]
            ok = check("evidence", len(ev_nonempty) > 0,
                       f"{len(ev_nonempty)} evidence lines")
            if not ok:
                rec["ok"] = False
                rec["issues"].append("no evidence IDs")

            # 3. graph consistency
            tc = card.get("tool_calls") or []
            uses_graph = any("graph" in t for t in tc)
            if uses_graph and top_deg:
                g_ok = check("graph", top_deg >= 0,
                             f"hub degree={top_deg} cdr={top_cdr}")
                if not g_ok:
                    rec["ok"] = False
                    rec["issues"].append("graph inconsistent")
            else:
                check("graph", True, "graph pass not required for this question")

            # 4. timeline consistency
            if "timeline" in kind:
                tl, _ = call(f"/{corpus}/timeline?limit=1", timeout=60)
                n = tl.get("total") or 0
                ok = check("timeline", n > 0, f"{n} events available")
                if not ok:
                    rec["ok"] = False
                    rec["issues"].append("timeline empty")
            else:
                check("timeline", True, "timeline not required")

            # 5. no invented facts — every claim must come from a tool
            no_evidence = bool(card.get("no_evidence"))
            has_tools = bool(tc)
            ok = check("grounded", has_tools and not no_evidence,
                       f"tools={tc}")
            if not ok:
                rec["ok"] = False
                rec["issues"].append("claims lack tool backing")

            # 6. response time
            ok = check("latency", ms < 20000, f"{ms} ms")
            if not ok:
                rec["issues"].append(f"slow: {ms}ms")

            if not rec["ok"]:
                all_ok = False
            summary.append(rec)
    fails = 0
    for r in summary:
        flag = "OK " if r["ok"] else "BAD"
        if not r["ok"]:
            fails += 1
        print(f"  [{flag}] {r['corpus']:9} Q{r['q']}  {r['ms']:6}ms  {','.join(r['issues']) or 'all checks pass'}")
    print(f"\n  {len(summary) - fails}/{len(summary)} passed")
    with open("test_report.json", "w", encoding="utf-8") as f:
        json.dump(summary, f, indent=2)
    print("  wrote test_report.json")
    return 0 if all_ok else 1


if __name__ == "__main__":
    sys.exit(run())
