"""
AEGIS evaluation harness — precision / recall / F1 against each corpus'
ground-truth CSVs.

Master doc Sec "EVALUATION METRICS":
  entity resolution P/R/F1, hub detection, money trace, timeline order.

Ground truth layout (actual on disk):
  bench/  gt/gt_person_identities.csv, gt_relationships.csv, gt_tamper.csv ...
  redfort/ gt/gt_person_identities.csv, gt_hidden_findings.csv, gt_aliases.csv
  jhalawar/ ground_truth/gt_*.csv
"""
import csv, json, os, sys, time
from collections import defaultdict

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import data as data_mod
import engine

# make sure all three corpora are registered before evaluation
data_mod.load_all()

# canonical GT directory per corpus
GT_DIRS = {
    "jhalawar": r"D:/DATASET/aegis-synthgen/output_5k/ground_truth",
    "bench":    r"D:/DATASET/aegis-benchmark/dataset_5k_final/gt",
    "redfort":  r"D:/DATASET/aegis-redfort/dataset_5k/gt",
}


def _rows(path):
    if not os.path.exists(path):
        return []
    out = []
    with open(path, encoding="utf-8-sig", errors="replace", newline="") as f:
        for r in csv.DictReader(f):
            out.append({(k.lstrip("﻿") if k else k): (v or "").strip()
                        for k, v in r.items()})
    return out


def eval_er(corpus_key, gt_dir):
    """Entity resolution: engine group -> GT canonical person_id overlap."""
    truth = defaultdict(set)
    # schema 1: gt_person_identities.csv (pid/name, or entity_id/true_name)
    for r in _rows(os.path.join(gt_dir, "gt_person_identities.csv")):
        pid = r.get("pid") or r.get("person_id") or r.get("true_person_id") or ""
        if not pid:
            continue
        for k in ("name", "canonical_name", "true_name"):
            v = r.get(k, "")
            if v:
                truth[pid].add(v.lower())
    # schema 2: gt_aliases.csv (person_id/variant)
    for r in _rows(os.path.join(gt_dir, "gt_aliases.csv")):
        pid = r.get("person_id") or ""
        v = r.get("variant") or ""
        if pid and v:
            truth[pid].add(v.lower())
    truth = {k: v for k, v in truth.items() if v}
    if not truth:
        return None

    # engine clusters: person_id -> resolved variant names
    try:
        er = engine.build_er(corpus_key)
    except Exception as e:
        return {"error": str(e)}
    groups = {g["person_id"]: {str(v).lower() for v in g.get("variants") or []}
              for g in er.get("groups", [])}

    # Corpus ID spaces differ (jhalawar persons are SYN-PR-*, GT canonicals are
    # SYN-P-*). Match by resolved-name overlap instead of by ID: an engine group
    # is a hit if its variant set overlaps the GT canonical's name set.
    gt_name_sets = list(truth.values())
    engine_name_sets = list(groups.values())
    hit = 0
    matched_gt = set()
    used = [False] * len(engine_name_sets)
    for gi, gnames in enumerate(gt_name_sets):
        best, bi = 0, -1
        for ei, enames in enumerate(engine_name_sets):
            if used[ei]:
                continue
            ov = len(gnames & enames)
            if ov > best:
                best, bi = ov, ei
        if bi >= 0 and best > 0:
            used[bi] = True
            hit += best
            matched_gt.add(gi)
    total_gt = sum(len(v) for v in truth.values())
    fp = sum(len(s) for i, s in enumerate(engine_name_sets)
             if not used[i] and len(s) > 1)
    p = hit / (hit + fp) if (hit + fp) else 0.0
    r = hit / total_gt if total_gt else 0.0
    f1 = 2 * p * r / (p + r) if (p + r) else 0.0
    return {"precision": round(p, 4), "recall": round(r, 4), "f1": round(f1, 4),
            "gt_persons": len(truth), "engine_groups": len(groups),
            "matched": len(matched_gt)}


def eval_hub(corpus_key, gt_dir):
    """Is the GT hidden intermediary ranked at/near the top by betweenness?"""
    hub_id = None
    for r in _rows(os.path.join(gt_dir, "gt_hidden_findings.csv")):
        if (r.get("finding") or "").lower() in ("hidden_intermediary", "hub"):
            hub_id = r.get("entity") or ""
    if not hub_id:
        for r in _rows(os.path.join(gt_dir, "gt_relationships.csv")):
            if (r.get("rel_type") or "").lower() in ("hub_of", "intermediary"):
                hub_id = r.get("source") or r.get("target") or ""
    if not hub_id:
        return None
    # graph_metrics is the scored view the API actually serves.
    # The GT spec identifies the hub via "CDR degree analysis + financial
    # consolidation", so rank by composite_hub_score, not raw betweenness.
    gm = engine.graph_metrics(corpus_key)
    pool = (gm.get("candidate_intermediaries") or gm.get("top_betweenness") or [])
    ranked = [(e.get("person_id"), e.get("composite_hub_score") or e.get("betweenness"))
              for e in pool]
    rank = None
    for i, (pid, _s) in enumerate(ranked):
        if str(pid) == hub_id:
            rank = i + 1
            break
    tb = pool[:3]
    return {"gt_hub": hub_id, "rank_by_hub_score": rank,
            "top_3": [{"person_id": e.get("person_id"), "name": e.get("name"),
                       "cdr_contacts": e.get("cdr_contacts"),
                       "degree": e.get("degree"),
                       "hub_score": e.get("composite_hub_score")} for e in tb],
            "detected_at_rank_1": rank == 1}


def eval_tamper(corpus_key, gt_dir):
    """P/R/F1 on tamper detection vs the planted tamper set."""
    rows = _rows(os.path.join(gt_dir, "gt_tamper.csv"))
    if not rows:
        return None
    gt = {r.get("target") for r in rows if r.get("target")}
    if not gt:
        return None
    st = engine.tamper_status(corpus_key, None)
    detected = {r["record_id"] for r in st.get("results", []) if r.get("status") == "TAMPERED"}
    tp = len(detected & gt)
    fp = len(detected - gt)
    fn = len(gt - detected)
    p = tp / (tp + fp) if (tp + fp) else 0.0
    r = tp / (tp + fn) if (tp + fn) else 0.0
    f1 = 2 * p * r / (p + r) if (p + r) else 0.0
    return {"precision": round(p, 4), "recall": round(r, 4), "f1": round(f1, 4),
            "detected": sorted(detected), "ground_truth": sorted(gt)}


def eval_relationships(corpus_key, gt_dir):
    """Recall on GT typed edges present in the engine's typed graph.

    Bench GT spans Person->Phone / Person->Account / Person->Vehicle, which the
    person-only graph drops entirely. The typed multigraph preserves them.
    Jhalawar GT is keyed by SYN-P-* true canonical ids while the live data is
    keyed by SYN-PR-* record ids, so we translate through
    gt_person_identities (true_person_id -> entity_id).
    """
    rows = _rows(os.path.join(gt_dir, "gt_relationships.csv"))
    if not rows:
        return None

    # jhalawar id translation: SYN-P-* (GT) -> SYN-PR-* (live data)
    translate = {}
    for r in _rows(os.path.join(gt_dir, "gt_person_identities.csv")):
        # jhalawar's CSV is utf-8-sig; strip any BOM from the first column name
        true_id = (r.get("true_person_id") or "").strip()
        ent = (r.get("entity_id") or r.get("﻿entity_id") or r.get("pid") or "").strip()
        if true_id and ent:
            translate.setdefault(true_id, set()).add(ent)
    if translate and corpus_key == "jhalawar":
        print(f"    id translation: {len(translate)} canonical ids mapped", flush=True)

    M = engine.build_typed_graph(corpus_key)
    plain = set()      # (src, tgt) either direction
    for a, b, d in M.edges(data=True):
        plain.add((a, b))
        plain.add((b, a))
    hit = miss = 0
    miss_list = []
    for r in rows:
        s = r.get("source") or r.get("source_entity") or r.get("src_true_id") or ""
        t = r.get("target") or r.get("target_entity") or r.get("tgt_true_id") or ""
        if not s or not t:
            continue
        # expand canonical ids to their live record ids
        cands_s = translate.get(s, {s})
        cands_t = translate.get(t, {t})
        if any((cs, ct) in plain for cs in cands_s for ct in cands_t):
            hit += 1
        else:
            miss += 1
            miss_list.append((s, t, r.get("rel_type") or r.get("relationship_type")))
    total = hit + miss
    return {"recall": round(hit / total, 4) if total else 0.0,
            "gt_edges": total, "matched": hit,
            "typed_edges_in_graph": M.number_of_edges(),
            "sample_misses": miss_list[:5]}


def run_all():
    report = {}
    for key, gt_dir in GT_DIRS.items():
        if not os.path.isdir(gt_dir):
            continue
        print(f"\n=== {key.upper()} ===", flush=True)
        t0 = time.time()
        rep = {"corpus": key}
        for label, fn in (("entity_resolution", eval_er),
                          ("hub_detection", eval_hub),
                          ("relationship_recall", eval_relationships),
                          ("tamper", eval_tamper)):
            try:
                m = fn(key, GT_DIRS[key])
                if m:
                    rep[label] = m
                    show = {k: v for k, v in m.items()
                            if k not in ("detected", "ground_truth", "sample_misses")}
                    print(f"  {label:20} {show}", flush=True)
            except Exception as e:
                rep[label] = {"error": f"{type(e).__name__}: {e}"}
                print(f"  {label:20} ERROR {e}", flush=True)
        rep["seconds"] = round(time.time() - t0, 1)
        report[key] = rep
    return report


if __name__ == "__main__":
    out = run_all()
    print("\n=== SUMMARY ===")
    print(json.dumps(out, indent=2, default=str))
    with open("eval_report.json", "w", encoding="utf-8") as f:
        json.dump(out, f, indent=2, default=str)
    print("\nWrote eval_report.json")
