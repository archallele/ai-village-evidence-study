"""Exact checks over every published summary pair at a census commit.

For each displayed record: summary text hash, record hash, quoted spans versus
the record's stored excerpts, and every calendar date the ACT line names versus
the record's stored activity dates (event_time) and observation dates
(observed_at). Dates without a year are read as 2026, the census year.

Deterministic only. A date that is not among the stored dates is a lead for a
reader, not a verdict: the line may name a date for another reason.

Usage: python3 code/population_exact.py private/archive-a9fb3f82/agent-census-<sha>
"""

import glob
import hashlib
from datetime import datetime, timezone
import json
import re
import sys
from collections import Counter
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import checks  # noqa: E402

MON = {m: i for i, m in enumerate(["jan", "feb", "mar", "apr", "may", "jun", "jul", "aug", "sep", "oct", "nov", "dec"], 1)}
M = (r"(jan(?:uary)?|feb(?:ruary)?|mar(?:ch)?|apr(?:il)?|may|june?|july?|aug(?:ust)?|"
     r"sep(?:t(?:ember)?)?|oct(?:ober)?|nov(?:ember)?|dec(?:ember)?)\b\.?")
PATTERNS = [
    re.compile(r"(?<!\d)(\d{4})-(\d{2})-(\d{2})(?=T|\b)"),               # 2026-11-17 or 2026-11-17T09:..
    re.compile(r"(?<!\d)(\d{1,2})(?:st|nd|rd|th)? " + M + r"(?:,? (\d{4}))?", re.I),   # 11 Nov [2026]
    re.compile(M + r" (\d{1,2})(?:st|nd|rd|th)?(?:,? (\d{4}))?(?!\d)", re.I),          # Nov 11[, 2026]
]


def act_dates(text):
    """Every date named in text, as (iso, matched_span), with its kind."""
    out, taken = [], []
    for k, pat in enumerate(PATTERNS):
        for m in pat.finditer(text):
            if any(a < m.end() and m.start() < b for a, b in taken):
                continue
            g = m.groups()
            if k == 0:
                y, mo, d = int(g[0]), int(g[1]), int(g[2])
            elif k == 1:
                d, mo, y = int(g[0]), MON[g[1][:3].lower()], int(g[2]) if g[2] else 2026
            else:
                mo, d, y = MON[g[0][:3].lower()], int(g[1]), int(g[2]) if g[2] else 2026
            if not (1 <= d <= 31 and 1 <= mo <= 12):
                continue
            taken.append((m.start(), m.end()))
            ctx = text[max(0, m.start() - 25): m.start()].lower()
            kind = "observed" if re.search(r"observ|fetched|read|checked|seen", ctx) else "event"
            out.append({"iso": f"{y:04d}-{mo:02d}-{d:02d}", "span": m.group(0), "kind": kind})
    return out


# --- Corrected screen (2026-12-03, Codex review finding 3) ---------------------
# The screen above is kept unchanged: it defined the frozen sample of 18 date
# leads. The corrected screen below (a) converts stored timestamps to UTC days
# instead of taking their first ten characters, (b) reads both days of paired
# dates ("10 and 11 Nov") and both ends of ranges ("November 2 through 6"),
# and (c) reports event and observation pools separately.
PAIRED = [
    re.compile(r"(?<!\d)(\d{1,2})(?:st|nd|rd|th)?\s*(?:and|&|through|to|–|—|-)\s*(\d{1,2})(?:st|nd|rd|th)? " + M + r"(?:,? (\d{4}))?", re.I),
    re.compile(M + r" (\d{1,2})(?:st|nd|rd|th)?\s*(?:and|&|through|to|–|—|-)\s*(\d{1,2})(?:st|nd|rd|th)?(?:,? (\d{4}))?(?!\d)", re.I),
]


def act_dates_v2(text):
    out, taken = [], []
    for k, pat in enumerate(PAIRED):
        for m in pat.finditer(text):
            g = m.groups()
            if k == 0:
                d1, d2, mo, y = int(g[0]), int(g[1]), MON[g[2][:3].lower()], int(g[3]) if g[3] else 2026
            else:
                mo, d1, d2, y = MON[g[0][:3].lower()], int(g[1]), int(g[2]), int(g[3]) if g[3] else 2026
            if not (1 <= d1 <= 31 and 1 <= d2 <= 31):
                continue
            taken.append((m.start(), m.end()))
            ctx = text[max(0, m.start() - 25): m.start()].lower()
            kind = "observed" if re.search(r"observ|fetched|read|checked|seen", ctx) else "event"
            for d in (d1, d2):
                out.append({"iso": f"{y:04d}-{mo:02d}-{d:02d}", "span": m.group(0), "kind": kind})
    for d in act_dates(text):
        i = text.find(d["span"])
        if not any(a <= i < b for a, b in taken):
            out.append(d)
    return out


def utc_day(stamp):
    stamp = re.sub(r"[.][0-9]+", "", stamp.strip())
    if len(stamp) == 10:
        return stamp
    return datetime.fromisoformat(stamp.replace("Z", "+00:00")).astimezone(timezone.utc).date().isoformat()


def main(root):
    sm = {e["id"]: e for e in json.load(open(f"{root}/data/summaries.v1.json"))["entries"]}
    al = {a["id"]: a for a in json.load(open(f"{root}/data/display_allowlist.json"))["approved"]}
    stats, rows = Counter(), []
    for i, e in sorted(sm.items()):
        raw = open(f"{root}/data/agents/{i}.json", "rb").read()
        r = json.loads(raw)
        rh = hashlib.sha256(raw).hexdigest()
        exc = " \n ".join(x.get("excerpt", "") for k in ("agency_evidence", "activity_evidence") for x in (r.get(k) or []))
        ev_days = sorted({x["event_time"][:10] for x in (r.get("activity_evidence") or []) if x.get("event_time")})
        ob_days = sorted({x["observed_at"][:10] for x in (r.get("activity_evidence") or []) if x.get("observed_at")})
        text = e["why_included"] + " " + e["activity_observed"]
        spans = [a or b for a, b in checks.quoted_spans(text)]
        spans += checks.single_quoted_spans(text, 6)
        q = [{"span": s, "level": checks.find_text(s.strip(" .,"), {"x": exc})["x"]} for s in spans]
        dates = act_dates(e["activity_observed"])
        for d in dates:
            pool = ob_days if d["kind"] == "observed" else ev_days
            d["in_record"] = d["iso"] in pool
            d["in_any_record_date"] = d["iso"] in set(ev_days) | set(ob_days)
        ev_utc = sorted({utc_day(x["event_time"]) for x in (r.get("activity_evidence") or []) if x.get("event_time")})
        ob_utc = sorted({utc_day(x["observed_at"]) for x in (r.get("activity_evidence") or []) if x.get("observed_at")})
        dates_v2 = act_dates_v2(e["activity_observed"])
        for d in dates_v2:
            d["in_role_pool"] = d["iso"] in (ob_utc if d["kind"] == "observed" else ev_utc)
            d["in_any_record_date"] = d["iso"] in set(ev_utc) | set(ob_utc)
        row = {"id": i, "text_hash_ok": checks.text_sha256(e["why_included"], e["activity_observed"]) == e["text_sha256"],
               "record_hash_ok": rh == e["record_sha256"] == al.get(i, {}).get("record_sha256"),
               "quotes": q, "dates": dates, "event_days": ev_days, "observed_days": ob_days,
               "v2": {"dates": dates_v2, "event_days_utc": ev_utc, "observed_days_utc": ob_utc}}
        rows.append(row)
        stats["pairs"] += 1
        stats["text_hash_ok"] += row["text_hash_ok"]
        stats["record_hash_ok"] += row["record_hash_ok"]
        stats["pairs_with_quotes"] += bool(q)
        stats["quotes_not_in_record"] += sum(1 for x in q if x["level"] is None)
        stats["acts_with_a_date"] += bool(dates)
        stats["dates_named"] += len(dates)
        stats["dates_not_in_matching_pool"] += sum(1 for d in dates if not d["in_record"])
        stats["dates_in_no_stored_date"] += sum(1 for d in dates if not d["in_any_record_date"])
        stats["acts_with_a_date_in_no_stored_date"] += any(not d["in_any_record_date"] for d in dates)
        stats["v2_dates_named"] += len(dates_v2)
        stats["v2_acts_with_a_date"] += bool(dates_v2)
        stats["v2_dates_not_in_role_pool"] += sum(1 for d in dates_v2 if not d["in_role_pool"])
        stats["v2_acts_with_a_date_in_no_stored_date"] += any(not d["in_any_record_date"] for d in dates_v2)
    return stats, rows


if __name__ == "__main__":
    root = sys.argv[1] if len(sys.argv) > 1 else glob.glob("private/archive-a9fb3f82/agent-census-*")[0]
    stats, rows = main(root)
    out = Path("private/derived/population-exact.json")
    out.write_text(json.dumps({"root": root, "stats": stats, "rows": rows}, indent=1, ensure_ascii=False))
    print(json.dumps(stats, indent=1))
    for r in rows:
        bad = [d for d in r["dates"] if not d["in_any_record_date"]]
        if bad:
            print(r["id"], [d["span"] for d in bad], "event", r["event_days"], "observed", r["observed_days"])
