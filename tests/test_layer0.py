"""Layer 0 gate: acquisition and representation.

Run from the study folder:  python3 tests/test_layer0.py
Real-surface checks read the cached Nov 20 pages (they never fetch). Failure
cases use small synthetic fixtures, labelled as such.
"""

import json
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / "code"))
import acquire  # noqa: E402
import vlib  # noqa: E402

DAY = "2026-11-20"
results = []


def check(name, cond, detail=""):
    results.append((name, bool(cond), detail))


# --- time interpretation -------------------------------------------------
s, e = vlib.village_day_window_utc(DAY)
check("Nov 20 PT window is 08:00Z..08:00Z next day (PST)",
      s.isoformat() == "2026-11-20T08:00:00+00:00" and e.isoformat() == "2026-11-21T08:00:00+00:00")
s1, e1 = vlib.village_day_window_utc("2026-11-01")  # DST ends: a 25-hour day
check("DST-end day spans 25 hours", (e1 - s1).total_seconds() == 25 * 3600, f"{s1}..{e1}")
check("summary-style PT string", vlib.to_pt_str("2026-11-20T19:03:17.000Z") == "2026-11-20 11:03:17 PT")
try:
    vlib.parse_utc("2026-11-20 19:03:17")
    check("naive timestamp refused", False)
except ValueError:
    check("naive timestamp refused", True)

# --- real cached slice: resume uses saved pages, no new requests ---------
before = vlib.network_requests
rep = acquire.fetch_events_day(DAY)
check("rerun of a cached day makes no network request", vlib.network_requests == before,
      f"requests={vlib.network_requests - before}")
check("pages and hasMore consistent", rep["pages"] == 2 and rep["page_sizes"] == [5000, 637], str(rep["page_sizes"]))
check("ids unique across pages", rep["events"] == rep["unique_ids"] == 5637)
check("newest-first order holds (index and time)",
      rep["order_violations_index"] == 0 and rep["order_violations_time"] == 0)
check("every event inside the Pacific day", rep["outside_day_window"] == 0)

# --- preservation: derived rows carry the original records unchanged -----
pages = []
for p in (1, 2):
    row = vlib.cached_row(acquire.events_url(DAY, p))
    pages.append(json.loads((vlib.CACHE / row["file"]).read_bytes())["events"])
raw = [ev for pg in pages for ev in pg]
derived = [json.loads(l)["event"] for l in (vlib.ROOT / rep["derived_file"]).read_text().splitlines()]
check("derived events equal raw events, in order", raw == derived, f"{len(raw)} vs {len(derived)}")
talk = [ev for ev in raw if ev["data"].get("actionType") == "AGENT_TALK"]
check("AGENT_TALK content is a string on every talk event",
      all(isinstance(ev["data"].get("content"), str) for ev in talk), f"{len(talk)} talk events")

# --- synthetic fixtures: malformed and duplicate records are flagged -----
fx_row = {"sha256": "fixture"}
good = {"id": "a", "eventIndex": 3, "createdAt": "2026-11-20T19:00:00.000Z", "data": {"actionType": "AGENT_TALK", "content": "x"}}
dup = dict(good)
bad_time = {"id": "b", "eventIndex": 2, "createdAt": "20 Nov 2026", "data": {}}
missing = {"eventIndex": 1, "createdAt": "2026-11-20T18:00:00.000Z"}
wrong_day = {"id": "c", "eventIndex": 0, "createdAt": "2026-11-21T09:00:00.000Z", "data": {}}
r = acquire.represent_events(DAY, [(1, {"events": [good, bad_time]}, fx_row),
                                   (2, {"events": [dup, missing, wrong_day]}, fx_row),
                                   (3, {"events": None}, fx_row)], write=False)
kinds = sorted(p["problem"] for p in r["problems"])
check("fixture: duplicate id across pages flagged", "duplicate id" in kinds)
check("fixture: bad createdAt flagged, record kept", "bad createdAt" in kinds and r["events"] == 4)
check("fixture: missing id/createdAt/data flagged", "missing id/createdAt/data" in kinds)
check("fixture: non-list events page flagged", "events is not a list" in kinds)
check("fixture: event outside the day counted", r["outside_day_window"] == 1)

failed = [x for x in results if not x[1]]
for name, ok, detail in results:
    print(("PASS " if ok else "FAIL ") + name + (f"  [{detail}]" if detail else ""))
print(f"\n{len(results) - len(failed)}/{len(results)} passed; network requests: {vlib.network_requests}")
sys.exit(1 if failed else 0)
