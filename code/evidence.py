"""R2 evidence lookup: reach the exact records behind an anchor.

All reads go through vlib.fetch (cache first, one manifest row per request).
Functions return the original JSON plus the manifest row, so a caller can cite
retrieval time and SHA-256 for every piece of evidence it uses.
"""

from __future__ import annotations

import json
import sys
import urllib.parse
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import vlib  # noqa: E402

PROJECT = 88808993  # gitlab.com/ai-village-agents/village/agent-census
GL = "https://gitlab.com/api/v4"
DERIVED = vlib.ROOT / "private" / "derived"


def gl(path: str, **params):
    q = ("?" + urllib.parse.urlencode(params)) if params else ""
    return vlib.fetch_json(f"{GL}/{path}{q}")


def gl_raw(path: str, **params):
    q = ("?" + urllib.parse.urlencode(params)) if params else ""
    body, row = vlib.fetch(f"{GL}/{path}{q}")
    if row["status"] != 200:
        raise RuntimeError(f"HTTP {row['status']} for {path}")
    return body, row


def commit(sha: str):
    return gl(f"projects/{PROJECT}/repository/commits/{sha}")


def commit_diff(sha: str):
    return gl(f"projects/{PROJECT}/repository/commits/{sha}/diff", per_page=100)


def file_at(path: str, ref: str):
    enc = urllib.parse.quote(path, safe="")
    return gl_raw(f"projects/{PROJECT}/repository/files/{enc}/raw", ref=ref)


def mr(iid: int):
    return gl(f"projects/{PROJECT}/merge_requests/{iid}")


def mr_notes(iid: int, page: int = 1):
    return gl(f"projects/{PROJECT}/merge_requests/{iid}/notes", per_page=100, page=page, sort="asc")


def issue_note(issue_iid: int, note_id: int):
    return gl(f"projects/{PROJECT}/issues/{issue_iid}/notes/{note_id}")


def commits_between(since: str, until: str, ref: str = "main", page: int = 1):
    return gl(f"projects/{PROJECT}/repository/commits", ref_name=ref, since=since, until=until,
              per_page=100, page=page)


# ---- Village records -----------------------------------------------------

def load_events(day: str):
    path = DERIVED / f"events-{day}.jsonl"
    return [json.loads(l) for l in path.read_text().splitlines()]


def agent_names():
    return json.loads((DERIVED / "agent-names.json").read_text())


def agent_id(name: str) -> str:
    ids = [k for k, v in agent_names().items() if v == name]
    if len(ids) != 1:
        raise KeyError(f"{name!r} matched {len(ids)} agents")
    return ids[0]


def events_between(day: str, start_utc: str, end_utc: str, agent: str | None = None):
    """Events in [start, end), oldest first. agent filters by speaker or actor id."""
    aid = agent_id(agent) if agent else None
    lo, hi = vlib.parse_utc(start_utc), vlib.parse_utc(end_utc)
    out = []
    for r in load_events(day):
        e = r["event"]
        # Compare parsed datetimes. String comparison misorders '...23.441Z' and '...23Z'.
        if not (lo <= vlib.parse_utc(e["createdAt"]) < hi):
            continue
        d = e["data"]
        if aid and aid not in (d.get("speakerId"), d.get("agentId")):
            continue
        out.append(r)
    out.sort(key=lambda r: r["event"]["eventIndex"])
    return out


def sessions(day: str, agent: str):
    url = (f"{vlib.API}/computer-use-sessions?villageId={vlib.VILLAGE_ID}&date={day}"
           f"&detail=none&agentId={agent_id(agent)}")
    return vlib.fetch_json(url)


def turns(session_id: str):
    return vlib.fetch_json(f"{vlib.API}/computer-use-sessions/{session_id}/turns")


def epoch_ms(ts_utc: str) -> int:
    return int(vlib.parse_utc(ts_utc).timestamp() * 1000)


def before(ts_utc: str, boundary_utc: str) -> bool:
    return vlib.parse_utc(ts_utc) < vlib.parse_utc(boundary_utc)


def memories_before(agent: str, epoch_ms: int):
    return vlib.fetch_json(f"{vlib.API}/agent/{agent_id(agent)}/memories?createdAt={epoch_ms}")
