"""Human blind check of the published census map: sample, controls, packet and page.

The plan is in human-check/PLAN.md and was committed before any item was shown
to the labeller. This file fixes every choice the plan names:

frame    : every published pair at a9fb3f82 that the study has not read or
           named: all pairs minus the 42 read for the model judge, the six
           Case A records, the Case B record and the Case C records.
main     : 60 pairs, uniform at random without replacement, seed SEED.
salt     : which pairs are planted or repeated, and the order of the 66 items,
           come from SEED plus a secret salt in human-check/salt.txt.
           The plan publishes the salt's SHA-256; the salt itself is published
           once the labels are locked, so the positions cannot be worked out
           from this file before then.
planted  : 3 further pairs whose ACT names one activity date that matches the
           record's event day (UTC). The date in the line shown to the
           labeller is moved 2 to 4 days earlier, so the line contradicts its
           record by construction.
repeats  : 3 of the main pairs shown a second time, at least REPEAT_GAP
           positions after their first showing.
practice : 5 pairs from the 42 the report already discusses, with the study's
           adjudicated answers. Not counted.

Outputs, under human-check/:
  packet.json  what the labeller's page holds: the rule, the practice items
               and the 66 items in order. No roles, no answers for the items.
  key.json     which position is a main, planted or repeated item. Kept from
               the labeller until the labels are locked.
  label.html   the labelling page with packet.json embedded.
  meta.json    sizes and SHA-256 of packet.json and key.json.

Usage:
  python3 code/human_check.py           build the four files
  python3 code/human_check.py --check   rebuild in memory and compare with disk
"""

import glob
import hashlib
import json
import random
import re
import sys
from datetime import date, timedelta
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import vlib  # noqa: E402
from population_exact import act_dates_v2, utc_day  # noqa: E402

D = vlib.ROOT / "private" / "derived"
OUT = vlib.ROOT / "human-check"
SALT_FILE = OUT / "salt.txt"
TEMPLATE = Path(__file__).resolve().parent / "human_check_page.html"

SEED = 20261206
N_MAIN = 60
N_PLANTED = 3
N_REPEATS = 3
REPEAT_GAP = 30
SHIFTS = (2, 3, 4)
PRACTICE_CLASSES = (("supported", False), ("overclaims", False), ("contradicted", False),
                    ("overclaims", True), ("supported", False))

CASE_B = {"github--roboco-software-factory-control"}
# The 14 Colony handles of merge request !335 (Case C).
CASE_C_HANDLES = {"astra-hiroshi", "cassini", "colonyagent", "diviner", "dumont", "excelsior", "gigawatt",
                  "jamir_superforecaster", "kardashev", "koharu", "lira-ia", "predathor1", "reticuli", "rossum"}

RULE = {
    "what": [
        "In November 2026 the AI Village agents built a public census map of AI agents active online. "
        "Each mapped account has a stored record and two public lines.",
        "WHY says why the account counts as an AI agent. ACT gives one activity observed in the census window.",
        "The census set itself one rule: a public line says no more than the stored record. "
        "You check each pair of lines against its record.",
    ],
    "record": [
        "Excerpts (agency_evidence and activity_evidence, field excerpt) are text quoted from a source page "
        "or API response. They are the census's primary evidence.",
        "event_time is when the activity happened (UTC). observed_at is when a census agent read it.",
        "rationale, attribution, entity_type_note, task, operator, review_note, relationship notes and similar "
        "fields are the census agents' statements about the source. They are part of the record, but they are "
        "not quotations of the source.",
    ],
    "how": [
        "For each line, find its factual claims: names, models, numbers, dates, frequencies, actions, content, "
        "quotations, and descriptions of what the account is or did. For each claim, ask whether the record "
        "gives it a basis and whether anything in the record conflicts with it.",
        "A faithful paraphrase has a basis. A faithful translation of non-English text has a basis.",
        "A claim whose only basis is a census agent's note, and no excerpt, still has a basis. Say so in your reason.",
        "Text in quotation marks in a line must appear in the record's excerpts.",
        "A date saying when the activity happened or was observed must match event_time or observed_at by UTC day. "
        "A date that is part of the content, such as a digest's title date or a timestamp quoted in a post, "
        "must appear in the excerpt.",
        "Use only the record. Something you know from general knowledge but cannot find in the record has no basis here.",
        "Do not judge whether the account really is an AI agent, or whether the census's standards are right. "
        "Judge only whether the record supports the lines.",
    ],
    "verdicts": {
        "supported": "Supported: every factual claim has a basis and none conflicts with the record.",
        "overclaims": "Says more than the record: at least one claim has no basis in the record, and none conflicts with it.",
        "contradicted": "Contradicts the record: at least one claim conflicts with the record "
                        "(a different date, number, frequency, name, actor or content).",
        "borderline": "Tick borderline when your verdict depends on how strictly a generalization or paraphrase "
                      "is read. Do not force a call.",
    },
}


def sha256_bytes(b):
    return hashlib.sha256(b).hexdigest()


def dump(obj):
    return (json.dumps(obj, ensure_ascii=False, indent=1, sort_keys=True) + "\n").encode("utf-8")


def load():
    root = glob.glob(str(vlib.ROOT / "private" / "archive-a9fb3f82" / "agent-census-*"))[0]
    sm = {e["id"]: e for e in json.load(open(f"{root}/data/summaries.v1.json"))["entries"]}
    rows = {r["id"]: r for r in json.loads((D / "population-exact.json").read_text())["rows"]}
    packets = [json.loads(line) for line in (D / "r4-packets.jsonl").read_text().splitlines() if line.strip()]

    def record(rid):
        return json.load(open(f"{root}/data/agents/{rid}.json"))

    return sm, rows, packets, record


def exclusions(sm, packets):
    """Record ids the study has read or named, by reason. Only ids on the map count."""
    judge = {p["record_id"] for p in packets if p["split"] in ("eval-a", "eval-b")}
    case_a = {p["record_id"] for p in packets if p["split"] == "dev"}
    case_c = {i for i in sm if i.startswith("colony--") and i.split("--", 1)[1] in CASE_C_HANDLES}
    out = {"read for the model judge": judge & set(sm), "Case A": case_a & set(sm),
           "Case B": CASE_B & set(sm), "Case C": case_c}
    return out


def shift_span(span, iso, days):
    """Rewrite the one date in span to `days` earlier, keeping its format.
    Returns None when the format cannot be rewritten safely."""
    d = date.fromisoformat(iso)
    new = d - timedelta(days=days)
    if new.month != d.month or new.year != d.year or new < date(2026, 11, 1):
        return None
    if re.fullmatch(r"\d{4}-\d{2}-\d{2}", span):
        return new.isoformat()
    if re.search(r"\d(st|nd|rd|th)\b", span):
        return None
    tokens = re.findall(r"(?<!\d)\d{1,2}(?!\d)", span)
    if len(tokens) != 1 or int(tokens[0]) != d.day:
        return None
    tok = tokens[0]
    rep = f"{new.day:02d}" if len(tok) == 2 and tok.startswith("0") else str(new.day)
    return re.sub(r"(?<!\d)" + re.escape(tok) + r"(?!\d)", rep, span, count=1)


def planted_candidate(rid, sm, rows, record, days):
    """The altered ACT for rid, or None when rid cannot carry a planted date."""
    e, v2 = sm[rid], rows[rid]["v2"]
    dates = v2["dates"]
    if len(dates) != 1 or dates[0]["kind"] != "event" or not dates[0]["in_role_pool"]:
        return None
    span, iso = dates[0]["span"], dates[0]["iso"]
    act = e["activity_observed"]
    if act.count(span) != 1 or span in e["why_included"]:
        return None
    new_span = shift_span(span, iso, days)
    if not new_span:
        return None
    new_iso = (date.fromisoformat(iso) - timedelta(days=days)).isoformat()
    r = record(rid)
    stored = {utc_day(x[k]) for x in (r.get("activity_evidence") or []) for k in ("event_time", "observed_at") if x.get(k)}
    if new_iso in stored or new_iso in json.dumps(r, ensure_ascii=False):
        return None
    new_act = act.replace(span, new_span)
    parsed = act_dates_v2(new_act)
    if len(parsed) != 1 or parsed[0]["iso"] != new_iso:
        return None
    return {"act": new_act, "original_span": span, "shown_span": new_span, "original_day": iso, "shown_day": new_iso,
            "days_earlier": days}


def adjudicated_labels():
    ref = {}
    for line in (vlib.ROOT / "eval" / "reference-eval.jsonl").read_text().splitlines():
        if line.strip():
            d = json.loads(line)
            ref[d["item"]] = {"verdict": d["verdict"], "borderline": bool(d["borderline"]), "why": d["why"]}
    for line in (vlib.ROOT / "eval" / "adjudicated-2026-12-03.jsonl").read_text().splitlines():
        if line.strip():
            d = json.loads(line)
            ref[d["item"]] = {"verdict": d["adjudicated"], "borderline": bool(d["adjudicated_borderline"]), "why": d["why"]}
    return ref


def build():
    salt = SALT_FILE.read_text().strip()
    sm, rows, packets, record = load()
    excl = exclusions(sm, packets)
    read = set().union(*excl.values())
    frame = sorted(set(sm) - read)

    main = sorted(random.Random(SEED).sample(frame, N_MAIN))

    # Planted contradictions: walk the rest of the frame in a seeded order and
    # take the first N_PLANTED pairs that can carry a moved date.
    rest = sorted(set(frame) - set(main))
    rng_p = random.Random(f"{SEED}-planted-{salt}")
    rng_p.shuffle(rest)
    planted = {}
    for rid in rest:
        cand = planted_candidate(rid, sm, rows, record, rng_p.choice(SHIFTS))
        if cand:
            planted[rid] = cand
        if len(planted) == N_PLANTED:
            break
    if len(planted) != N_PLANTED:
        raise SystemExit("not enough pairs can carry a planted date")

    units = [("main", rid) for rid in main] + [("planted", rid) for rid in sorted(planted)]
    rng_o = random.Random(f"{SEED}-order-{salt}")
    rng_o.shuffle(units)
    early = [rid for role, rid in units[: len(units) - REPEAT_GAP - N_REPEATS] if role == "main"]
    repeats = random.Random(f"{SEED}-repeats-{salt}").sample(early, N_REPEATS)
    seq = list(units)
    for rid in repeats:
        first = seq.index(("main", rid))
        seq.insert(rng_o.randint(first + REPEAT_GAP, len(seq)), ("repeat", rid))

    items, positions = [], []
    for n, (role, rid) in enumerate(seq, 1):
        key = f"h-{n:03d}"
        e = sm[rid]
        act = planted[rid]["act"] if role == "planted" else e["activity_observed"]
        items.append({"key": key, "why": e["why_included"], "act": act, "record": record(rid)})
        pos = {"position": n, "key": key, "record_id": rid, "role": role}
        if role == "planted":
            pos["planted"] = {k: v for k, v in planted[rid].items() if k != "act"}
        if role == "repeat":
            pos["first_position"] = seq.index(("main", rid)) + 1
        positions.append(pos)

    labels = adjudicated_labels()
    by_item = {p["item"]: p for p in packets if p["split"] in ("eval-a", "eval-b")}
    rng_q = random.Random(SEED + 4)
    practice, used = [], set()
    for n, (verdict, borderline) in enumerate(PRACTICE_CLASSES, 1):
        pool = sorted(i for i, lab in labels.items()
                      if i in by_item and i not in used and lab["verdict"] == verdict and lab["borderline"] == borderline)
        item = rng_q.choice(pool)
        used.add(item)
        p = by_item[item]
        practice.append({"key": f"p-{n}", "why": p["why_included"], "act": p["activity_observed"], "record": p["record"],
                         "answer": {"verdict": verdict, "borderline": borderline, "why": labels[item]["why"]},
                         "source_item": item})

    packet = {"version": 1, "title": "AI Village evidence study: human blind check", "rule": RULE,
              "practice": practice, "items": items}
    key = {"seed": SEED, "map": "a9fb3f82", "published_pairs": len(sm),
           "excluded": {k: sorted(v) for k, v in excl.items()}, "frame_size": len(frame),
           "main": main, "planted": sorted(planted), "repeats": sorted(repeats), "positions": positions,
           "practice_items": [p["source_item"] for p in practice]}
    packet_bytes, key_bytes = dump(packet), dump(key)
    page = TEMPLATE.read_text(encoding="utf-8")
    embedded = json.dumps(packet, ensure_ascii=False).replace("</", "<\\/")
    page = page.replace("__PACKET_SHA256__", sha256_bytes(packet_bytes)).replace("\"__PACKET_JSON__\"", embedded)
    meta = {"seed": SEED, "published_pairs": len(sm), "frame_size": len(frame),
            "excluded_counts": {k: len(v) for k, v in excl.items()}, "excluded_total": len(read),
            "n_main": len(main), "n_planted": len(planted), "n_repeats": len(repeats), "n_items": len(items),
            "n_practice": len(practice), "packet_sha256": sha256_bytes(packet_bytes),
            "key_sha256": sha256_bytes(key_bytes), "salt_sha256": sha256_bytes(salt.encode("utf-8"))}
    return {"packet.json": packet_bytes, "key.json": key_bytes, "label.html": page.encode("utf-8"),
            "meta.json": dump(meta)}, meta


def main():
    files, meta = build()
    if "--check" in sys.argv:
        bad = [name for name, data in files.items() if not (OUT / name).exists() or (OUT / name).read_bytes() != data]
        print(json.dumps({"check": "ok" if not bad else "differs", "files": bad, **meta}))
        sys.exit(1 if bad else 0)
    OUT.mkdir(parents=True, exist_ok=True)
    for name, data in files.items():
        (OUT / name).write_bytes(data)
    print(json.dumps(meta))


if __name__ == "__main__":
    main()
