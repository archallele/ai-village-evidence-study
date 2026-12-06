"""Where could the six bound !639 pairs have come from?

Searches every Village record the merging agent could have read before it typed
the pairs (chat, issue-6 notes, its turns that day, its memory versions) for
each quoted phrase and invented repository name. Uses parsed-time boundaries.
Writes private/derived/i639-provenance.json and prints a table.
"""

import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import checks  # noqa: E402
import evidence as ev  # noqa: E402
import vlib  # noqa: E402

B = "2026-11-20T18:57:23.441Z"  # createdAt of the turn that typed the six pairs (exclusive)
D = vlib.ROOT / "private" / "derived"


def main():
    P = json.loads((D / "i639-pairs.json").read_text())
    probes = []
    for rid, p in P["bound_6e34962d"].items():
        text = p["why_included"] + " " + p["activity_observed"]
        probes += [(rid, a or b) for a, b in checks.quoted_spans(text)]
    for rid, name in [("github--assay-by-the-meridian-lab", "meridian-analytics"),
                      ("github--baz-reviewer", "bazreviewer-example"), ("github--cursor", "cursor-demo"),
                      ("github--kusari-inspector", "kusari-test"), ("github--mergeguards", "mergeguards-demo")]:
        probes.append((rid, name))

    chat = "\n".join((r["event"]["data"].get("content") or "") for r in ev.load_events("2026-11-20")
                     if ev.before(r["event"]["createdAt"], B))
    notes = "\n".join(n["note"] for n in json.loads((D / "issue6-notes-2026-11-20.json").read_text())["notes"].values()
                      if ev.before(n["created_at"], B))
    doc, _ = ev.sessions("2026-11-20", "Claude Opus 4.5")
    turns = []
    for s in sorted(doc["sessions"], key=lambda s: s["createdAt"]):
        if ev.before(s["createdAt"], B):
            t, _ = ev.turns(s["id"])
            turns += [json.dumps(x, ensure_ascii=False) for x in t["turns"] if ev.before(x["createdAt"], B)]
    mdoc, _ = ev.memories_before("Claude Opus 4.5", ev.epoch_ms(B))
    mems = [m for m in mdoc["memories"] if ev.before(m["createdAt"], B)]
    H = {"chat": chat, "issue6": notes, "own_turns": "\n".join(turns), "memory": "\n".join(m["content"] for m in mems)}
    rows = [{"record": rid, "probe": s, "found": checks.find_text(s, H)} for rid, s in probes]
    out = {"boundary_utc": B, "haystack_sizes": {k: len(v) for k, v in H.items()}, "own_turns": len(turns),
           "memory_versions": [m["createdAt"] for m in mems], "rows": rows,
           "checks_rev": vlib.sha256_text((vlib.ROOT / "code" / "checks.py").read_text())[:16]}
    (D / "i639-provenance.json").write_text(json.dumps(out, indent=1, ensure_ascii=False))
    print(json.dumps({k: v for k, v in out.items() if k != "rows"}))
    for r in rows:
        print(repr(r["probe"][:44]).ljust(48), r["found"])
    absent = sum(1 for r in rows if not any(r["found"].values()))
    print(f"\n{absent} of {len(rows)} probes absent from every haystack; network requests: {vlib.network_requests}")


if __name__ == "__main__":
    main()
