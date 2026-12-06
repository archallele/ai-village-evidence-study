"""Account for the support judge's held-out runs. Deterministic counting only.

Reads private/runs/eval-{k}/output.jsonl (pass 1) and eval-{k}r (pass 2),
the frozen reference eval/reference-eval.jsonl, and writes
eval/judge-results.json (verdicts only, no record text).

With --check it writes nothing and exits 1 unless the rescored result is
identical to the tracked eval/judge-results.json.
"""

import json
import sys
from collections import Counter
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
RUNS = ROOT / "private" / "runs"


def load(pass_suffix):
    out = {}
    for k in range(1, 6):
        f = RUNS / f"eval-{k}{pass_suffix}" / "output.jsonl"
        for line in f.read_text().splitlines():
            line = line.strip()
            if line.startswith("{"):
                d = json.loads(line)
                out[d["item"]] = d
    return out


def flag(v):
    return "problem" if v in ("overclaims", "contradicted") else "supported"


def main():
    ref = {json.loads(l)["item"]: json.loads(l) for l in (ROOT / "eval" / "reference-eval.jsonl").read_text().splitlines()}
    p1, p2 = load(""), load("r")
    items = sorted(ref)
    assert set(p1) == set(ref) == set(p2), "every item must come back once in each pass"
    rows, c = [], Counter()
    for it in items:
        r, a, b = ref[it], p1[it], p2[it]
        row = {"item": it, "split": it[:6], "reference": r["verdict"], "reference_borderline": r["borderline"],
               "pass1": a["verdict"], "pass1_borderline": a["borderline"],
               "pass2": b["verdict"], "pass2_borderline": b["borderline"]}
        rows.append(row)
        c["items"] += 1
        c["pass1_agree_3way"] += a["verdict"] == r["verdict"]
        c["pass2_agree_3way"] += b["verdict"] == r["verdict"]
        c["pass1_agree_flag"] += flag(a["verdict"]) == flag(r["verdict"])
        c["pass2_agree_flag"] += flag(b["verdict"]) == flag(r["verdict"])
        c["passes_agree_3way"] += a["verdict"] == b["verdict"]
        c["passes_agree_flag"] += flag(a["verdict"]) == flag(b["verdict"])
        clear = not r["borderline"]
        c["reference_clear"] += clear
        if clear:
            c["pass1_agree_flag_on_clear"] += flag(a["verdict"]) == flag(r["verdict"])
            c["pass2_agree_flag_on_clear"] += flag(b["verdict"]) == flag(r["verdict"])
        if clear and flag(r["verdict"]) == "problem":
            c["reference_clear_problems"] += 1
            c["pass1_caught_clear_problems"] += flag(a["verdict"]) == "problem"
            c["pass2_caught_clear_problems"] += flag(b["verdict"]) == "problem"
        if flag(r["verdict"]) == "supported":
            c["reference_supported"] += 1
            c["pass1_flagged_reference_supported"] += flag(a["verdict"]) == "problem"
            c["pass2_flagged_reference_supported"] += flag(b["verdict"]) == "problem"
            c["both_passes_flagged_reference_supported"] += flag(a["verdict"]) == flag(b["verdict"]) == "problem"
        for p, d in (("pass1", a), ("pass2", b)):
            c[f"{p}_{flag(d['verdict'])}"] += 1
            c[f"{p}_borderline"] += bool(d["borderline"])
    by_split = {}
    for s in ("eval-a", "eval-b"):
        rs = [x for x in rows if x["split"] == s]
        by_split[s] = {"n": len(rs),
                       "reference_problem": sum(flag(x["reference"]) == "problem" for x in rs),
                       "pass1_problem": sum(flag(x["pass1"]) == "problem" for x in rs),
                       "pass2_problem": sum(flag(x["pass2"]) == "problem" for x in rs),
                       "both_passes_problem": sum(flag(x["pass1"]) == flag(x["pass2"]) == "problem" for x in rs)}
    out = {"counts": dict(c), "by_split": by_split, "rows": rows}
    tracked = ROOT / "eval" / "judge-results.json"
    if "--check" in sys.argv:
        same = tracked.exists() and json.loads(tracked.read_text()) == out
        print("rescored judge results " + ("match" if same else "DIFFER from") + " eval/judge-results.json")
        sys.exit(0 if same else 1)
    tracked.write_text(json.dumps(out, indent=1))
    print(json.dumps(out["counts"], indent=1))
    print(json.dumps(by_split, indent=1))
    for x in rows:
        if not (x["pass1"] == x["pass2"] == x["reference"]):
            print(f"{x['item'][:50]:50} ref {x['reference']}{'(b)' if x['reference_borderline'] else ''}"
                  f" | p1 {x['pass1']}{'(b)' if x['pass1_borderline'] else ''}"
                  f" | p2 {x['pass2']}{'(b)' if x['pass2_borderline'] else ''}")


if __name__ == "__main__":
    main()
