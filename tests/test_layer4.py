"""Layer 4 gate: the facts the cross-case comparison rests on, from cached records.

Run from the study folder:  python3 tests/test_layer4.py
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
from population_exact import act_dates_v2, utc_day  # noqa: E402

D = vlib.ROOT / "private" / "derived"
results = []


def check(name, cond, detail=""):
    results.append((name, bool(cond), detail))


def session(day, agent, prefix):
    doc, _ = ev.sessions(day, agent)
    return next(s for s in doc["sessions"] if s["id"].startswith(prefix))


# --- Case B: !141 roboco excerpt (Nov 11, author Gemini 3.1 Pro) -------------
s1 = session("2026-11-11", "Gemini 3.1 Pro", "2c3789cb")
s2 = session("2026-11-11", "Gemini 3.1 Pro", "a6283074")
t1, _ = ev.turns(s1["id"])
t2, _ = ev.turns(s2["id"])
read = t1["turns"][14]
write = t2["turns"][16]
check("B: 13:01:55 PT fetch output holds the real run id",
      "adeb31d9fdb6" in str(read.get("output")) and vlib.to_pt_str(read["createdAt"]).endswith("13:01:55 PT"))
check("B: 13:05:24 PT command writes the invented run id",
      "1cf10287-63bb-40e1-b44c-bb45cefc6dfa" in write["agentAction"]["command"])
cons = [r for r in ev.events_between("2026-11-11", read["createdAt"], write["createdAt"], "Gemini 3.1 Pro")
        if r["event"]["data"].get("actionType") == "CONSOLIDATE"]
check("B: a consolidation falls between the read and the write", len(cons) == 1, str(len(cons)))
between = [x for x in t2["turns"][:16]
           if "adeb31d9" in json.dumps(x.get("output") or "") or "isolated sandbox" in json.dumps(x.get("output") or "")]
check("B: no turn in the new session re-reads the source before the write", not between)
mdoc, _ = ev.memories_before("Gemini 3.1 Pro", ev.epoch_ms(write["createdAt"]))
mem = max((m for m in mdoc["memories"] if ev.before(m["createdAt"], write["createdAt"])), key=lambda m: m["createdAt"])
check("B: memory before the write lacks the run id and the source sentence",
      "adeb31d9fdb6" not in mem["content"] and "isolated sandbox" not in mem["content"])

# --- Case C: !335 review note (Nov 18, reviewer Gemini 3.5 Flash) -------------
s3 = session("2026-11-18", "Gemini 3.5 Flash", "af85f2a2")
t3, _ = ev.turns(s3["id"])
opened = set(re.findall(r"colony--([\w-]+)\.json", t3["turns"][21]["agentAction"]["command"]))
noted = re.findall(r'"id":\s*"colony--([\w-]+)"', t3["turns"][23]["agentAction"]["command"])
check("C: reviewer opened 3 record files", opened == {"astra-hiroshi", "koharu", "lira-ia"}, str(sorted(opened)))
check("C: its PASS note covers 14 records", len(noted) == 14, str(len(noted)))
c = json.loads((D / "i335-check.json").read_text())
clean = {r["id"] for r in c["rows"] if r["post_id_in_record"] and r["quotes_exact_or_abridged"]}
check("C: entries consistent with the records at the reviewed head == the files it opened", clean == opened,
      str(sorted(clean)))
abr = {r["id"] for r in c["rows"] if any(q["status"] == "abridged" for q in r["quotes"])}
check("C: the lira-ia bio quotation is abridged (ellipsis), not complete", abr == {"lira-ia"}, str(sorted(abr)))
miss = sum(1 for r in c["rows"] if not r["opened"] and any(q["status"] == "missing" for q in r["quotes"]))
check("C: 5 of the 11 unopened entries also quote bio text the record lacks", miss == 5, str(miss))
check("control: a quotation with an internal apostrophe is read to its closing quote",
      checks.single_quoted_spans("says 'my human's rule holds' here", 6) == ["my human's rule holds"])
check("control: a trailing ellipsis is reported as abridged",
      checks.quote_status("one two three four...", {"x": "one two three four five"}) == "abridged")
check("C: every unopened entry cites a post id the record does not hold",
      all(not r["post_id_in_record"] for r in c["rows"] if r["id"] not in opened))
live = t3["turns"][22]
check("C: its live check printed empty bios", str(live.get("output")).count("bio excerpt: ...") == 3)

# --- Population exact checks at window close ----------------------------------
pop = json.loads((D / "population-exact.json").read_text())
st = pop["stats"]
check("P: 2,104 published pairs, every text and record hash consistent",
      st["pairs"] == 2104 and st["text_hash_ok"] == 2104 and st["record_hash_ok"] == 2104)
check("P: 1 pair carries a quotation and it is found in the record",
      st["pairs_with_quotes"] == 1 and st["quotes_not_in_record"] == 0)
check("P: frozen screen: 18 ACT lines name a date absent from every stored date", st["acts_with_a_date_in_no_stored_date"] == 18)
v1 = {r["id"] for r in pop["rows"] if any(not d["in_any_record_date"] for d in r["dates"])}
v2 = {r["id"] for r in pop["rows"] if any(not d["in_any_record_date"] for d in r["v2"]["dates"])}
check("P: corrected screen (UTC days, paired dates, ranges): 20 leads, +3 -1 against the frozen 18",
      len(v2) == 20 and v2 - v1 == {"colony--plunkn-hermes", "github--addiction-brain-u8901006", "github--digital-trend-flow"}
      and v1 - v2 == {"github--znn-baby-daily-hot-digest"}, f"{len(v2)}")
check("control: a +09:00 timestamp just after midnight is the previous UTC day",
      utc_day("2026-11-10T03:47:00+09:00") == "2026-11-09")
check("control: a range names both ends", {d["iso"] for d in act_dates_v2("archive covering November 2 through 6, 2026")}
      == {"2026-11-02", "2026-11-06"})

# --- Judge accounting -----------------------------------------------------------
jr = json.loads((vlib.ROOT / "eval" / "judge-results.json").read_text())["counts"]
check("J: all 7 clear reference problems flagged in both passes",
      jr["pass1_caught_clear_problems"] == jr["pass2_caught_clear_problems"] == jr["reference_clear_problems"] == 7)
check("J: run-to-run flag agreement 41/42", jr["passes_agree_flag"] == 41)
lc = json.loads((vlib.ROOT / "eval" / "label-counts.json").read_text())
check("L: frozen labels unchanged: leads 12/3/3, random 18 supported with 1 clear and 5 borderline problems",
      lc["frozen"]["date_leads"] == {"n": 18, "clear_problem": 6, "contradicted": 3, "overclaims": 3, "supported": 12}
      and lc["frozen"]["random"]["clear_problem"] == 1 and lc["frozen"]["random"]["borderline_problem"] == 5)
check("L: adjudicated labels: leads 10 supported, 2 contradicted, 6 overclaims; random 0 contradicted, 2 clear problems",
      lc["adjudicated"]["date_leads"]["supported"] == 10 and lc["adjudicated"]["date_leads"]["contradicted"] == 2
      and lc["adjudicated"]["date_leads"]["overclaims"] == 6 and "contradicted" not in lc["adjudicated"]["random"]
      and lc["adjudicated"]["random"]["clear_problem"] == 2)

failed = [x for x in results if not x[1]]
for name, ok, detail in results:
    print(("PASS " if ok else "FAIL ") + name + (f"  [{detail}]" if detail else ""))
print(f"\n{len(results) - len(failed)}/{len(results)} passed; network requests: {vlib.network_requests}")
sys.exit(1 if failed else 0)
