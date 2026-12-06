"""Gate for the human blind check: the sample, the controls and the packet.

Run from the study folder:  python3 tests/test_human_check.py

It prints no record id and no position, so its output can be shown to the
labeller without telling which items are planted or repeated.
"""

import hashlib
import json
import random
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / "code"))
import human_check as hc  # noqa: E402
import vlib  # noqa: E402
from population_exact import act_dates_v2, utc_day  # noqa: E402

OUT = vlib.ROOT / "human-check"
results = []


def check(name, cond, detail=""):
    results.append((name, bool(cond), detail))


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


sm, rows, packets, record = hc.load()
packet = json.loads((OUT / "packet.json").read_text())
key = json.loads((OUT / "key.json").read_text())
meta = json.loads((OUT / "meta.json").read_text())
page = (OUT / "label.html").read_text()
positions = key["positions"]
items = {i["key"]: i for i in packet["items"]}

# A. frame
excluded = set().union(*map(set, key["excluded"].values()))
frame = sorted(set(sm) - excluded)
check("A: 2,104 published pairs; 63 excluded (42 judge, 6 Case A, 1 Case B, 14 Case C); frame 2,041",
      len(sm) == 2104 and {k: len(v) for k, v in key["excluded"].items()} ==
      {"read for the model judge": 42, "Case A": 6, "Case B": 1, "Case C": 14}
      and len(excluded) == 63 and key["frame_size"] == len(frame) == 2041)
check("A: every excluded id is on the map", excluded <= set(sm))

# B. main sample
main = key["main"]
check("B: main sample is 60 distinct pairs from the frame", len(main) == len(set(main)) == 60 and set(main) <= set(frame))
check("B: main sample is the seeded draw (seed 20261206) from the sorted frame",
      main == sorted(random.Random(20261206).sample(frame, 60)))

# C. planted contradictions
planted = [p for p in positions if p["role"] == "planted"]
ok_c = len(planted) == 3
for p in planted:
    rid, d = p["record_id"], p["planted"]
    r = record(rid)
    stored = {utc_day(x[k]) for x in (r.get("activity_evidence") or []) for k in ("event_time", "observed_at") if x.get(k)}
    events = {utc_day(x["event_time"]) for x in (r.get("activity_evidence") or []) if x.get("event_time")}
    shown = items[p["key"]]["act"]
    parsed = act_dates_v2(shown)
    ok_c = ok_c and rid in frame and rid not in main and d["original_day"] in events and d["shown_day"] not in stored \
        and d["days_earlier"] in (2, 3, 4) and shown == sm[rid]["activity_observed"].replace(d["original_span"], d["shown_span"]) \
        and shown != sm[rid]["activity_observed"] and len(parsed) == 1 and parsed[0]["iso"] == d["shown_day"] \
        and items[p["key"]]["why"] == sm[rid]["why_included"] and items[p["key"]]["record"] == r
check("C: 3 planted pairs, outside the main sample; the published date matched the record's event day, "
      "the shown date is 2 to 4 days earlier and is nowhere in the record; nothing else is changed", ok_c)

# D. repeats
repeats = [p for p in positions if p["role"] == "repeat"]
ok_d = len(repeats) == 3
for p in repeats:
    first = positions[p["first_position"] - 1]
    ok_d = ok_d and first["role"] == "main" and first["record_id"] == p["record_id"] \
        and p["position"] - p["first_position"] >= 30 \
        and {k: v for k, v in items[p["key"]].items() if k != "key"} == {k: v for k, v in items[first["key"]].items() if k != "key"}
check("D: 3 repeats of main pairs, each at least 30 positions after its first showing, shown identically", ok_d)

# E. order and unaltered main items
check("E: 66 items in positions 1 to 66 with keys h-001 to h-066",
      [p["position"] for p in positions] == list(range(1, 67))
      and [p["key"] for p in positions] == [f"h-{n:03d}" for n in range(1, 67)] == [i["key"] for i in packet["items"]])
check("E: roles are 60 main, 3 planted, 3 repeats, and every main pair appears once as main",
      sorted(p["record_id"] for p in positions if p["role"] == "main") == main)
ok_e = all(items[p["key"]]["why"] == sm[p["record_id"]]["why_included"]
           and items[p["key"]]["act"] == sm[p["record_id"]]["activity_observed"]
           and items[p["key"]]["record"] == record(p["record_id"]) for p in positions if p["role"] != "planted")
check("E: main and repeated items show the published lines and the stored record unchanged", ok_e)

# F. the packet tells nothing about roles
check("F: each packet item holds only act, key, record and why",
      all(sorted(i) == ["act", "key", "record", "why"] for i in packet["items"]))
check("F: the packet holds no key material", sorted(packet) == ["items", "practice", "rule", "title", "version"]
      and "first_position" not in json.dumps(packet) and "days_earlier" not in json.dumps(packet))

# G. practice
labels = hc.adjudicated_labels()
judge_items = {p["item"]: p for p in packets if p["split"] in ("eval-a", "eval-b")}
ok_g = len(packet["practice"]) == 5
for want, p in zip(hc.PRACTICE_CLASSES, packet["practice"]):
    lab = labels[p["source_item"]]
    ok_g = ok_g and p["source_item"] in judge_items and (lab["verdict"], lab["borderline"]) == want \
        and p["answer"] == {"verdict": lab["verdict"], "borderline": lab["borderline"], "why": lab["why"]}
check("G: 5 practice pairs from the 42 already read, one per planned class, with the adjudicated answers",
      ok_g and len({p["source_item"] for p in packet["practice"]}) == 5)

# H. the page
start = page.index("const PACKET = ") + len("const PACKET = ")
end = page.index(";\nconst TEST")
embedded = json.loads(page[start:end].replace("<\\/", "</"))
check("H: the page embeds exactly packet.json and names its hash",
      embedded == packet and f'const PACKET_SHA256 = "{sha(OUT / "packet.json")}";' in page)
check("H: the page holds no placeholder and no key material",
      "__PACKET" not in page and "first_position" not in page and "days_earlier" not in page)

# I. commitments
check("I: meta.json names the hashes of packet.json, key.json and the salt",
      meta["packet_sha256"] == sha(OUT / "packet.json") and meta["key_sha256"] == sha(OUT / "key.json")
      and meta["salt_sha256"] == hashlib.sha256((OUT / "salt.txt").read_text().strip().encode()).hexdigest())

# K. date rewriting
check("K: an ISO date moves back and keeps its form", hc.shift_span("2026-11-18", "2026-11-18", 3) == "2026-11-15")
check("K: day-first and month-first dates keep their form",
      hc.shift_span("18 Nov 2026", "2026-11-18", 3) == "15 Nov 2026"
      and hc.shift_span("Nov 18, 2026", "2026-11-18", 2) == "Nov 16, 2026"
      and hc.shift_span("November 9", "2026-11-09", 4) == "November 5")
check("K: ordinals and dates that would leave November are refused",
      hc.shift_span("18th November", "2026-11-18", 2) is None and hc.shift_span("2 Nov 2026", "2026-11-02", 3) is None)

# L. repeatable
files, _ = hc.build()
check("L: a rebuild gives the same four files byte for byte",
      all((OUT / name).read_bytes() == data for name, data in files.items()))

failed = [x for x in results if not x[1]]
for name, ok, detail in results:
    print(("PASS " if ok else "FAIL ") + name + (f"  [{detail}]" if detail else ""))
print(f"\n{len(results) - len(failed)}/{len(results)} passed; network requests: {vlib.network_requests}")
sys.exit(1 if failed else 0)
