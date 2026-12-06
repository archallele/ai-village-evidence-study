"""Write one batch input file for the support judge, and score its output.

    python3 code/r4_batch.py build <batch-name> <prompt-file> <item-id> [<item-id> ...]
    python3 code/r4_batch.py score <batch-name> <output-file> <reference-file>

build writes private/runs/<batch-name>/input.md (prompt + items) and input.sha256.
The judge is told to read exactly that file. score parses the judge's JSON
lines, checks every item came back once, and compares with the reference.
"""

import hashlib
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
PACKETS = ROOT / "private" / "derived" / "r4-packets.jsonl"
RUNS = ROOT / "private" / "runs"  # inputs carry whole records; kept out of Git


def build(name, prompt_file, items):
    packets = {json.loads(l)["item"]: json.loads(l) for l in PACKETS.read_text().splitlines()}
    prompt = (ROOT / prompt_file).read_text()
    parts = [prompt, "\n## Items\n"]
    for it in items:
        p = packets[it]
        parts.append(json.dumps({"item": it, "WHY": p["why_included"], "ACT": p["activity_observed"],
                                 "record": p["record"]}, ensure_ascii=False, indent=1))
        parts.append("\n")
    text = "\n".join(parts)
    d = RUNS / name
    d.mkdir(parents=True, exist_ok=True)
    (d / "input.md").write_text(text)
    sha = hashlib.sha256(text.encode()).hexdigest()
    meta = {"batch": name, "prompt_file": prompt_file,
            "prompt_sha256": hashlib.sha256(prompt.encode()).hexdigest(),
            "input_sha256": sha, "items": items, "chars": len(text)}
    (d / "meta.json").write_text(json.dumps(meta, indent=1))
    print(json.dumps(meta))


def parse(output_text):
    rows = []
    for line in output_text.splitlines():
        line = line.strip().strip(",")
        if line.startswith("{") and line.endswith("}"):
            try:
                rows.append(json.loads(line))
            except json.JSONDecodeError:
                pass
    return rows


def score(name, output_file, reference_file):
    d = RUNS / name
    meta = json.loads((d / "meta.json").read_text())
    rows = parse((ROOT / output_file).read_text())
    ref = {json.loads(l)["item"]: json.loads(l) for l in (ROOT / reference_file).read_text().splitlines()}
    got = {}
    for r in rows:
        got.setdefault(r.get("item"), []).append(r)
    report = {"batch": name, "returned": len(rows), "expected": len(meta["items"]),
              "missing": [i for i in meta["items"] if i not in got],
              "duplicates": [i for i, v in got.items() if len(v) > 1],
              "unexpected": [i for i in got if i not in meta["items"]], "items": []}
    for it in meta["items"]:
        if it not in got:
            continue
        j, rf = got[it][0], ref.get(it)
        report["items"].append({"item": it, "judge": j.get("verdict"), "judge_borderline": j.get("borderline"),
                                "reference": rf and rf["verdict"], "reference_borderline": rf and rf["borderline"],
                                "agree": bool(rf) and j.get("verdict") == rf["verdict"],
                                "reason": j.get("reason")})
    (d / "score.json").write_text(json.dumps(report, indent=1, ensure_ascii=False))
    agree = sum(x["agree"] for x in report["items"])
    print(json.dumps({k: v for k, v in report.items() if k != "items"}))
    print(f"agreement {agree}/{len(report['items'])}")
    for x in report["items"]:
        mark = "  " if x["agree"] else "XX"
        print(mark, x["item"][:52].ljust(52), "judge", x["judge"], "(b)" if x["judge_borderline"] else "",
              "| ref", x["reference"], "(b)" if x["reference_borderline"] else "")


if __name__ == "__main__":
    if sys.argv[1] == "build":
        build(sys.argv[2], sys.argv[3], sys.argv[4:])
    else:
        score(sys.argv[2], sys.argv[3], sys.argv[4])
