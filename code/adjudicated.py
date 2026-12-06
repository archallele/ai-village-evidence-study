"""Frozen and adjudicated labels side by side (Codex review finding 10).

The frozen reference (eval/reference-eval.jsonl) was committed before any judge
output existed and is never edited; all agreement figures use it. The
adjudicated labels apply the post-hoc changes in eval/adjudicated-2026-12-03.jsonl,
each with its reason and source, and are reported separately.
Writes eval/label-counts.json.
"""

import json
from collections import Counter
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent


def counts(labels):
    out = {}
    for split in ("a", "b"):
        rs = [x for x in labels if x["item"].split("-")[1] == split]
        c = Counter()
        for x in rs:
            c[x["verdict"]] += 1
            if x["verdict"] != "supported" and not x["borderline"]:
                c["clear_problem"] += 1
            if x["verdict"] != "supported" and x["borderline"]:
                c["borderline_problem"] += 1
        out[{"a": "date_leads", "b": "random"}[split]] = {"n": len(rs), **dict(sorted(c.items()))}
    return out


def main():
    frozen = [json.loads(l) for l in (ROOT / "eval" / "reference-eval.jsonl").read_text().splitlines() if l.strip()]
    changes = {c["item"]: c for c in map(json.loads, (ROOT / "eval" / "adjudicated-2026-12-03.jsonl").read_text().splitlines()) if c}
    adj = []
    for x in frozen:
        c = changes.get(x["item"])
        if c:
            assert (x["verdict"], x["borderline"]) == (c["frozen"], c["frozen_borderline"]), x["item"]
            adj.append({**x, "verdict": c["adjudicated"], "borderline": c["adjudicated_borderline"]})
        else:
            adj.append(x)
    assert len(changes) == sum(1 for x in frozen if x["item"] in changes)
    out = {"frozen": counts(frozen), "adjudicated": counts(adj), "changed_items": sorted(changes)}
    (ROOT / "eval" / "label-counts.json").write_text(json.dumps(out, indent=1))
    print(json.dumps(out, indent=1))


if __name__ == "__main__":
    main()
