"""Rebuild every derived file the tests and analyses read, from cached responses.

    python3 code/derive.py            # all steps, cache-first
    python3 code/derive.py --check    # rebuild into a temp folder and compare hashes

Each step uses the same URLs the study used, so a warm cache makes no requests.
"""

import base64
import hashlib
import io
import json
import re
import sys
import tarfile
import tempfile
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import checks  # noqa: E402
import evidence as ev  # noqa: E402
import vlib  # noqa: E402

GL_WEB = "https://gitlab.com/ai-village-agents/village/agent-census/-"
CLOSE = "a9fb3f823a8068d5f4dafca7ea987a112dc17355"   # main at window close
REVIEWED_335 = "53048f1ba790dd9a23b3dfc9f0bf2fd629fff859"


def agent_names(out):
    body, _ = vlib.fetch("https://theaidigest.org/village/llms.txt")
    o = json.loads(re.search(r"## Overview\s*```json\s*(\{.*?\})\s*```", body.decode(), re.S).group(1))
    (out / "agent-names.json").write_text(json.dumps({a["id"]: a["name"] for a in o["agents"]}, indent=0))


def i639_pairs(out):
    d, _ = ev.commit_diff("0ee3a1ec")
    diff = d[0]["diff"]

    def pairs(sign):
        res, cur = {}, None
        for line in diff.splitlines():
            m = re.match(r'^[ +-]\s+"id": "([^"]+)"', line)
            if m:
                cur = m.group(1)
                res.setdefault(cur, {})
                continue
            if line.startswith(sign):
                m = re.match(r'^[+-]\s+"(why_included|activity_observed|text_sha256)": "(.*)",?$', line)
                if m and cur:
                    res[cur][m.group(1)] = json.loads('"' + m.group(2) + '"')
        return res
    (out / "i639-pairs.json").write_text(json.dumps({"bound_6e34962d": pairs("-"), "repaired_0ee3a1ec": pairs("+")}, indent=1))


def i639_records(out):
    pairs = json.loads((out / "i639-pairs.json").read_text())
    recs = {}
    for rid in pairs["bound_6e34962d"]:
        body, _ = ev.file_at(f"data/agents/{rid}.json", "6e34962d6d7c3444b03026d15e46b2d186a23b7a")
        recs[rid] = json.loads(body)
    (out / "i639-records-6e34962d.json").write_text(json.dumps(recs, indent=1))


def issue6_notes(out):
    cur = {"created_at": "2026-11-20 18:15:00.000000000 +0000", "id": "4288100000", "_kd": "n"}
    c = base64.b64encode(json.dumps(cur, separators=(",", ":")).encode()).decode()
    u = f"{GL_WEB}/issues/6/discussions.json?per_page=100&cursor={c}"
    body, row = vlib.fetch(u)
    keep = {}
    for n in (n for d in json.loads(body) for n in d["notes"]):
        if n["created_at"] < "2026-11-21T08:00:00Z":
            k = {x: n.get(x) for x in ("id", "created_at", "updated_at", "last_edited_at", "last_edited_by",
                                       "system", "note", "note_html")}
            k["author"] = n["author"]["username"]
            keep[str(n["id"])] = k
    (out / "issue6-notes-2026-11-20.json").write_text(json.dumps(
        {"source_url": u, "source_sha256": row["sha256"], "retrieved_at": row["retrieved_at"], "notes": keep}, indent=1))


def _safe_extract(tf, dest):
    root = dest.resolve()
    for m in tf.getmembers():
        target = (dest / m.name).resolve()
        if not str(target).startswith(str(root)) or m.issym() or m.islnk():
            raise RuntimeError(f"unsafe archive member {m.name}")
    tf.extractall(dest)


def close_archive(_out):
    dest = vlib.ROOT / "private" / "archive-a9fb3f82"
    if any(dest.glob("agent-census-*")):
        return
    body, _ = vlib.fetch(f"https://gitlab.com/api/v4/projects/88808993/repository/archive.tar.gz?sha={CLOSE}", timeout=300)
    dest.mkdir(parents=True, exist_ok=True)
    _safe_extract(tarfile.open(fileobj=io.BytesIO(body), mode="r:gz"), dest)


def i335_check(out):
    body, _ = vlib.fetch(f"https://gitlab.com/api/v4/projects/88808993/repository/archive.tar.gz?sha={REVIEWED_335}&path=data/agents",
                         timeout=300)
    tf = tarfile.open(fileobj=io.BytesIO(body), mode="r:gz")
    files = {m.name.split("/")[-1]: m for m in tf.getmembers() if m.isfile() and "/colony--" in m.name}
    nb, _ = vlib.fetch(f"{GL_WEB}/merge_requests/335/discussions.json")
    n = next(x for d in json.loads(nb) for x in d["notes"] if str(x["id"]) == "4268292435")
    blk = next(b for s, b, _ in checks.extract_json_blocks(n["note"]) if s == "ok")
    opened = {"astra-hiroshi", "koharu", "lira-ia"}
    rows = []
    for e in blk:
        rid = e["id"]
        short = rid.split("--", 1)[1]
        m = files.get(rid + ".json")
        r = json.load(tf.extractfile(m)) if m else None
        uu = re.findall(r"[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12}", e.get("activity_observed", ""))
        urls = " ".join(x.get("url", "") for x in (r or {}).get("activity_evidence", []))
        q = [a or b for a, b in checks.quoted_spans(e.get("why_included", ""))]
        q += checks.single_quoted_spans(e.get("why_included", ""), 12)
        exc = " ".join(x.get("excerpt", "") for x in (r or {}).get("agency_evidence", []))
        qs = [checks.quote_status(s, {"x": exc}) for s in q]
        rows.append({"id": short, "opened": short in opened, "record_present": r is not None,
                     "post_id_in_record": r is not None and all(u in urls for u in uu),
                     "quotes": [{"span": s, "status": st} for s, st in zip(q, qs)],
                     "quotes_in_record": all(st == "exact" for st in qs),
                     "quotes_exact_or_abridged": all(st in ("exact", "abridged") for st in qs)})
    (out / "i335-check.json").write_text(json.dumps({"head": REVIEWED_335, "note": "4268292435", "rows": rows}, indent=1))


STEPS = [agent_names, i639_pairs, i639_records, issue6_notes, close_archive, i335_check]


def main():
    check = "--check" in sys.argv
    real = vlib.ROOT / "private" / "derived"
    out = Path(tempfile.mkdtemp(prefix="derive-")) if check else real
    out.mkdir(parents=True, exist_ok=True)
    for step in STEPS:
        step(out)
    if check:
        for f in sorted(out.iterdir()):
            a = hashlib.sha256(f.read_bytes()).hexdigest()
            b = hashlib.sha256((real / f.name).read_bytes()).hexdigest() if (real / f.name).exists() else None
            print(("SAME " if a == b else "DIFF ") + f.name)
    print("network requests:", vlib.network_requests)


if __name__ == "__main__":
    main()
