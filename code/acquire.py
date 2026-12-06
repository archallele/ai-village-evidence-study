"""R0 acquisition and R1 representation for one village day.

Usage (from the study folder):
    python3 code/acquire.py events 2026-11-20 [--max-requests N]
    python3 code/acquire.py sessions 2026-11-20
    python3 code/acquire.py turns SESSION_ID
    python3 code/acquire.py gitlab PATH_WITHIN_API   (e.g. projects/88808993/merge_requests/639)

Every run is cache-first: pages already retrieved are read from disk and never
requested again. --max-requests stops after N network requests, to prove that
an interrupted run resumes from saved pages.
"""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import vlib  # noqa: E402

DERIVED = vlib.ROOT / "private" / "derived"


class RequestBudget(Exception):
    pass


def _guard(max_requests):
    if max_requests is not None and vlib.network_requests >= max_requests:
        raise RequestBudget(f"stopped after {vlib.network_requests} network requests")


def events_url(day: str, page: int) -> str:
    u = f"{vlib.API}/events?villageId={vlib.VILLAGE_ID}&date={day}"
    return u if page == 1 else u + f"&page={page}"


def fetch_events_day(day: str, max_requests=None) -> dict:
    """Fetch every page of one day's events. Returns a completeness report."""
    pages, page = [], 1
    while True:
        url = events_url(day, page)
        if vlib.cached_row(url) is None:
            _guard(max_requests)
        doc, row = vlib.fetch_json(url)
        pages.append((page, doc, row))
        if not doc.get("hasMore"):
            break
        page += 1
        if page > 200:
            raise RuntimeError("more than 200 pages; refusing to continue")
    return represent_events(day, pages)


def represent_events(day: str, pages, write: bool = True) -> dict:
    """R1: one row per event, original record untouched, derived fields named."""
    start, end = vlib.village_day_window_utc(day)
    rows, seen_ids, problems = [], {}, []
    for page, doc, row in pages:
        evs = doc.get("events")
        if not isinstance(evs, list):
            problems.append({"page": page, "problem": "events is not a list"})
            continue
        for pos, ev in enumerate(evs):
            rid = ev.get("id")
            if rid is None or ev.get("createdAt") is None or "data" not in ev:
                problems.append({"page": page, "pos": pos, "problem": "missing id/createdAt/data",
                                 "keys": sorted(ev.keys())})
            if rid in seen_ids:
                problems.append({"page": page, "pos": pos, "problem": "duplicate id",
                                 "first_seen": seen_ids[rid], "id": rid})
                continue
            seen_ids[rid] = (page, pos)
            derived = {"page": page, "pos": pos, "source_sha256": row["sha256"]}
            try:
                dt = vlib.parse_utc(ev["createdAt"])
                derived["pt"] = vlib.to_pt_str(ev["createdAt"])
                derived["in_day_window"] = start <= dt < end
            except Exception as e:  # malformed timestamp: keep the record, flag it
                derived["time_error"] = str(e)
                problems.append({"page": page, "pos": pos, "problem": "bad createdAt",
                                 "value": ev.get("createdAt")})
            rows.append({"event": ev, "derived": derived})

    # Ordering and index checks on the representation, not on the raw pages.
    idx = [r["event"].get("eventIndex") for r in rows]
    times = [r["event"].get("createdAt") for r in rows]
    non_desc_index = sum(1 for a, b in zip(idx, idx[1:]) if a is not None and b is not None and b >= a)
    non_desc_time = sum(1 for a, b in zip(times, times[1:]) if a and b and b > a)
    outside = sum(1 for r in rows if r["derived"].get("in_day_window") is False)
    types = {}
    for r in rows:
        t = (r["event"].get("data") or {}).get("actionType")
        types[t] = types.get(t, 0) + 1
    gaps = []
    ordered = sorted(i for i in idx if isinstance(i, int))
    for a, b in zip(ordered, ordered[1:]):
        if b - a > 1:
            gaps.append((a, b))

    out = DERIVED / f"events-{day}.jsonl"
    if write:
        DERIVED.mkdir(parents=True, exist_ok=True)
        with out.open("w") as fh:
            for r in rows:
                fh.write(json.dumps(r, ensure_ascii=False, sort_keys=True) + "\n")

    return {
        "day": day,
        "window_utc": [start.isoformat(), end.isoformat()],
        "pages": len(pages),
        "page_sizes": [len(d.get("events") or []) for _, d, _ in pages],
        "page_sha256": [r["sha256"][:16] for _, _, r in pages],
        "events": len(rows),
        "unique_ids": len(seen_ids),
        "eventIndex_min_max": [min(ordered), max(ordered)] if ordered else None,
        "eventIndex_gaps": len(gaps),
        "eventIndex_gap_examples": gaps[:5],
        "order_violations_index": non_desc_index,
        "order_violations_time": non_desc_time,
        "outside_day_window": outside,
        "action_types": types,
        "problems": problems[:20],
        "problem_count": len(problems),
        "derived_file": str(out.relative_to(vlib.ROOT)),
        "network_requests_this_run": vlib.network_requests,
    }


def fetch_sessions_day(day: str) -> dict:
    url = f"{vlib.API}/computer-use-sessions?villageId={vlib.VILLAGE_ID}&date={day}&detail=none"
    doc, row = vlib.fetch_json(url)
    sessions = doc if isinstance(doc, list) else doc.get("sessions", doc)
    DERIVED.mkdir(parents=True, exist_ok=True)
    out = DERIVED / f"sessions-{day}.json"
    out.write_text(json.dumps(sessions, ensure_ascii=False, indent=1))
    return {"day": day, "type": type(doc).__name__,
            "keys": list(doc.keys()) if isinstance(doc, dict) else None,
            "sessions": len(sessions) if isinstance(sessions, list) else None,
            "sha256": row["sha256"][:16], "network_requests_this_run": vlib.network_requests}


def fetch_turns(session_id: str) -> dict:
    url = f"{vlib.API}/computer-use-sessions/{session_id}/turns"
    doc, row = vlib.fetch_json(url)
    turns = doc.get("turns", [])
    return {"session": session_id, "turns": len(turns), "sha256": row["sha256"][:16],
            "network_requests_this_run": vlib.network_requests}


def fetch_gitlab(path: str):
    url = f"https://gitlab.com/api/v4/{path}"
    body, row = vlib.fetch(url)
    return {"url": url, "status": row["status"], "bytes": row["bytes"], "sha256": row["sha256"][:16],
            "network_requests_this_run": vlib.network_requests}


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("kind", choices=["events", "sessions", "turns", "gitlab"])
    ap.add_argument("arg")
    ap.add_argument("--max-requests", type=int, default=None)
    a = ap.parse_args(argv)
    try:
        if a.kind == "events":
            rep = fetch_events_day(a.arg, a.max_requests)
        elif a.kind == "sessions":
            rep = fetch_sessions_day(a.arg)
        elif a.kind == "turns":
            rep = fetch_turns(a.arg)
        else:
            rep = fetch_gitlab(a.arg)
    except RequestBudget as e:
        rep = {"stopped": str(e)}
    print(json.dumps(rep, indent=1, default=str))


if __name__ == "__main__":
    main()
