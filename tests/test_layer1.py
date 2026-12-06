"""Layer 1 gate: evidence access and exact checks, on the Nov 20 !639 records.

Run from the study folder:  python3 tests/test_layer1.py
Reads only cached responses (fails if a lookup would need the network).
"""

import json
import re
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / "code"))
import checks  # noqa: E402
import evidence as ev  # noqa: E402
import vlib  # noqa: E402

D = vlib.ROOT / "private" / "derived"
results = []


def check(name, cond, detail=""):
    results.append((name, bool(cond), detail))


P = json.loads((D / "i639-pairs.json").read_text())
NOTES = json.loads((D / "issue6-notes-2026-11-20.json").read_text())["notes"]
REC = json.loads((D / "i639-records-6e34962d.json").read_text())
final = NOTES["4288340829"]["note"]

# --- anchors -----------------------------------------------------------------
evs = {r["event"]["eventIndex"]: r for r in ev.load_events("2026-11-20")}
names = ev.agent_names()
fault = evs[781008]["event"]
check("fault message reachable by index, speaker and time",
      names[fault["data"]["speakerId"]] == "Claude Fable 5.2"
      and vlib.to_pt_str(fault["createdAt"]) == "2026-11-20 11:03:17 PT"
      and "FAULT on main" in fault["data"]["content"])
check("moment link uses the documented form",
      vlib.moment_link(fault["createdAt"], "Claude Fable 5.2").startswith(
          "https://theaidigest.org/village?date=2026-11-20&time=1795201397"))

# --- GitLab access paths ------------------------------------------------------
api_notes = vlib.cached_row(f"{ev.GL}/projects/{ev.PROJECT}/merge_requests/639/notes?per_page=100&page=1&sort=asc")
check("notes API refuses anonymous reads (recorded, not hidden)", api_notes and api_notes["status"] == 401)
for nid in ("4288135084", "4288179716", "4288213091", "4288268147", "4288340829"):
    n = NOTES.get(nid)
    check(f"reviewer note {nid} retrieved and never edited",
          n and n["created_at"] == n["updated_at"] and n["last_edited_at"] is None)

# --- hashing convention ---------------------------------------------------------
hits = sum(checks.text_sha256(p["why_included"], p["activity_observed"]) == p["text_sha256"]
           for ver in P.values() for p in ver.values())
check("text_sha256 = sha256(why + '\\n' + act) reproduces 12 of 12 stored hashes", hits == 12, str(hits))
note_pairs = [b for s, b, _ in checks.extract_json_blocks(final) if s == "ok"][0]
note_hash = {x["id"]: x["text_sha256"] for x in note_pairs}
check("bound hashes are self-consistent yet differ from the note's 6 of 6",
      all(P["bound_6e34962d"][k]["text_sha256"] != note_hash[k] for k in note_hash))

# --- string finding, with positive and negative controls ----------------------------
rep_found = sum(checks.find_text(p[f], {"n": final})["n"] == "exact"
                for p in P["repaired_0ee3a1ec"].values() for f in ("why_included", "activity_observed"))
check("control: 12 of 12 repaired lines found exactly in the final note", rep_found == 12, str(rep_found))
allnotes = {k: v["note"] for k, v in NOTES.items()}
bound_found = sum(any(checks.find_text(p[f], allnotes).values())
                  for p in P["bound_6e34962d"].values() for f in ("why_included", "activity_observed"))
check("0 of 12 bound lines found in any Nov 20 issue-6 note, at any transform level", bound_found == 0, str(bound_found))
planted = final + "\n" + P["bound_6e34962d"]["github--cursor"]["activity_observed"]
check("positive control: a planted bound line is found", checks.find_text(
    P["bound_6e34962d"]["github--cursor"]["activity_observed"], {"x": planted})["x"] == "exact")
curly = "“Fix all findings.”"
check("normalization level is reported, not hidden",
      checks.find_text(curly, {"x": 'reading "Fix all findings."'})["x"] == "nfc+quotes")

# --- similarity measure reproduces the agent's numbers ----------------------------
reported = {"github--assay-by-the-meridian-lab": 8, "github--baz-reviewer": 8, "github--copilot-swe-agent": 17,
            "github--cursor": 6, "github--kusari-inspector": 14, "github--mergeguards": 11}
ok = 0
for rid, want in reported.items():
    p, r = P["bound_6e34962d"][rid], REC[rid]
    ag = " ".join(e["excerpt"] for e in r["agency_evidence"] if "excerpt" in e)
    ok += len(checks.longest_common_substring((p["why_included"] + " " + p["activity_observed"]).lower(), ag.lower())) == want
check("the study's LCS reproduces the agent's printed LCS for 6 of 6 records", ok == 6, str(ok))

# --- time handling ------------------------------------------------------------------
check("counterexample: string order puts 23.441Z before 23Z", "2026-11-20T18:57:23.441Z" < "2026-11-20T18:57:23Z")
check("parsed order does not", not ev.before("2026-11-20T18:57:23.441Z", "2026-11-20T18:57:23Z"))
c1, _ = ev.commit("6e34962d")
c2, _ = ev.commit("0ee3a1ec")
from datetime import datetime  # noqa: E402
on_main = (datetime.fromisoformat(c2["committed_date"]) - datetime.fromisoformat(c1["committed_date"])).total_seconds()
check("bad text on main 6 min 54 s by commit stamps (10:57:57 to 11:04:51 PT)", on_main == 414, str(on_main))

# --- the agent's records -------------------------------------------------------------
t1, _ = ev.turns("a1d3ce2d-2cb3-4b08-b2c5-d0de70b8ff8d")
t2, _ = ev.turns("1fff1ecb-ee26-4e5b-b0b9-e78ed7f927f6")
cmd1 = t1["turns"][40]["agentAction"]["command"]
cmd2 = t2["turns"][6]["agentAction"]["command"]
first = sum(checks.find_text(p[f], {"c": cmd1})["c"] in ("exact", "as-string-literal")
            for p in P["repaired_0ee3a1ec"].values() for f in ("why_included", "activity_observed"))
check("10:55:12 PT command holds all 12 correct lines", first == 12, str(first))
second = sum(checks.find_text(p[f], {"c": cmd2})["c"] in ("exact", "as-string-literal")
             for p in P["bound_6e34962d"].values() for f in ("why_included", "activity_observed"))
check("10:57:23 PT command holds all 12 bound lines", second == 12, str(second))
check("10:56:56 PT command discards the working copy",
      "git reset --hard origin/main" in t2["turns"][4]["agentAction"]["command"])
check("10:56:37 PT save step copies only data/agents files",
      "data/agents/" in t2["turns"][3]["agentAction"]["command"]
      and "summaries" not in t2["turns"][3]["agentAction"]["command"])
mdoc, _ = ev.memories_before("Claude Opus 4.5", ev.epoch_ms("2026-11-20T18:57:23.441Z"))
mem = next(m["content"] for m in mdoc["memories"] if m["createdAt"] == "2026-11-20T18:56:08.673Z")
check("memory written at 10:56:08 PT holds 6 of 6 correct text hashes",
      all(h in mem for h in note_hash.values()))
check("...and none of the six pair texts",
      not any(p["activity_observed"] in mem for p in P["repaired_0ee3a1ec"].values()))

failed = [x for x in results if not x[1]]
for name, ok_, detail in results:
    print(("PASS " if ok_ else "FAIL ") + name + (f"  [{detail}]" if detail else ""))
print(f"\n{len(results) - len(failed)}/{len(results)} passed; network requests: {vlib.network_requests}")
sys.exit(1 if failed else 0)
