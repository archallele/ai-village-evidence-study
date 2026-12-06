"""Build the evidence packets for the R4 support judgment.

dev   : the 12 !639 pairs (6 bound at 6e34962d, 6 repaired at 0ee3a1ec) with
        the records as stored at 6e34962d (record files did not change in the fix).
eval-a: every published pair at a9fb3f82 whose ACT names a date that is not
        among its record's stored event or observation dates (population_exact.py).
eval-b: a uniform random sample of 24 other published pairs at a9fb3f82,
        seed 20261123.

A packet holds exactly what the judge sees: the two public lines and the
whole stored record. Nothing else.
"""

import glob
import json
import random
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import vlib  # noqa: E402

D = vlib.ROOT / "private" / "derived"
SEED = 20261123
N_RANDOM = 24


def evidence(r):
    """The whole stored record. A first version kept only urls, dates and
    excerpts; that dropped rationale, attribution and entity notes, some of
    which support a line and some of which contradict it."""
    return r


def main():
    packets = []
    pairs = json.loads((D / "i639-pairs.json").read_text())
    recs = json.loads((D / "i639-records-6e34962d.json").read_text())
    for ver, label in (("bound_6e34962d", "bound"), ("repaired_0ee3a1ec", "repaired")):
        for rid, p in pairs[ver].items():
            packets.append({"item": f"dev-{label}-{rid}", "split": "dev", "record_id": rid, "source": f"!639 {label}",
                            "why_included": p["why_included"], "activity_observed": p["activity_observed"],
                            "record": evidence(recs[rid])})
    root = glob.glob(str(vlib.ROOT / "private" / "archive-a9fb3f82" / "agent-census-*"))[0]
    pop = json.loads((D / "population-exact.json").read_text())
    leads = sorted(r["id"] for r in pop["rows"] if any(not d["in_any_record_date"] for d in r["dates"]))
    others = sorted(r["id"] for r in pop["rows"] if r["id"] not in set(leads))
    rnd = sorted(random.Random(SEED).sample(others, N_RANDOM))
    sm = {e["id"]: e for e in json.load(open(f"{root}/data/summaries.v1.json"))["entries"]}
    for split, ids in (("eval-a", leads), ("eval-b", rnd)):
        for rid in ids:
            r = json.load(open(f"{root}/data/agents/{rid}.json"))
            packets.append({"item": f"{split}-{rid}", "split": split, "record_id": rid, "source": "main a9fb3f82",
                            "why_included": sm[rid]["why_included"], "activity_observed": sm[rid]["activity_observed"],
                            "record": evidence(r)})
    out = D / "r4-packets.jsonl"
    out.write_text("".join(json.dumps(p, ensure_ascii=False) + "\n" for p in packets))
    meta = {"seed": SEED, "n_leads": len(leads), "n_random": len(rnd), "population": len(pop["rows"]),
            "sha256": vlib.sha256_text(out.read_text())}
    (D / "r4-packets.meta.json").write_text(json.dumps(meta, indent=1))
    print(json.dumps(meta))


if __name__ == "__main__":
    main()
