"""Shared helpers for the AI Village evidence study.

R0 acquisition: every network read goes through fetch(), which serves from the
local cache when the URL was already retrieved and otherwise performs one GET,
saves the exact bytes, and appends one manifest row (URL, retrieval time, HTTP
status, size, SHA-256). Nothing here writes to the Village or GitLab.

R1 representation helpers convert timestamps explicitly and keep originals.
"""

from __future__ import annotations

import hashlib
import json
import os
import time
import urllib.error
import urllib.request
from datetime import date, datetime, timedelta, timezone
from pathlib import Path
from zoneinfo import ZoneInfo

ROOT = Path(__file__).resolve().parent.parent
CACHE = ROOT / "private" / "cache"
MANIFEST = CACHE / "manifest.jsonl"
PT = ZoneInfo("America/Los_Angeles")
VILLAGE_ID = "00ebc425-074c-466f-ab2d-5aa2efa445aa"
API = "https://theaidigest.org/village/api"
USER_AGENT = "village-evidence-study/0.1 (read-only research reader)"
MIN_INTERVAL_S = 1.0
# Response headers kept in the manifest: pagination and caching evidence only.
KEEP_HEADERS = {"link", "x-next-page", "x-next-page-cursor", "x-page", "x-per-page", "x-total",
                "x-total-pages", "last-modified", "etag", "age", "date", "cache-control"}

_last_request_at = 0.0
network_requests = 0  # per-process counter, read by tests


def url_key(url: str) -> str:
    return hashlib.sha256(url.encode()).hexdigest()[:24]


def _manifest_index() -> dict:
    idx = {}
    if MANIFEST.exists():
        for line in MANIFEST.read_text().splitlines():
            if line.strip():
                row = json.loads(line)
                idx[row["url"]] = row  # latest row for a URL wins
    return idx


def cached_row(url: str):
    return _manifest_index().get(url)


def fetch(url: str, *, refresh: bool = False, timeout: float = 120.0):
    """Return (body_bytes, manifest_row). Cache first; one GET otherwise."""
    global _last_request_at, network_requests
    CACHE.mkdir(parents=True, exist_ok=True)
    row = None if refresh else cached_row(url)
    if row is not None:
        body = (CACHE / row["file"]).read_bytes()
        if hashlib.sha256(body).hexdigest() != row["sha256"]:
            raise RuntimeError(f"cache file changed on disk: {row['file']}")
        return body, row

    wait = MIN_INTERVAL_S - (time.monotonic() - _last_request_at)
    if wait > 0:
        time.sleep(wait)
    req = urllib.request.Request(url, headers={"User-Agent": USER_AGENT})
    retrieved_at = datetime.now(timezone.utc).isoformat(timespec="milliseconds")
    started = time.monotonic()
    try:
        with urllib.request.urlopen(req, timeout=timeout) as resp:
            status, body = resp.status, resp.read()
            ctype = resp.headers.get("Content-Type", "")
            clen = resp.headers.get("Content-Length")
            hdrs = {k.lower(): v for k, v in resp.headers.items() if k.lower() in KEEP_HEADERS}
    except urllib.error.HTTPError as e:
        status, body, ctype, clen = e.code, e.read(), e.headers.get("Content-Type", ""), None
        hdrs = {k.lower(): v for k, v in e.headers.items() if k.lower() in KEEP_HEADERS}
    _last_request_at = time.monotonic()
    network_requests += 1

    digest = hashlib.sha256(body).hexdigest()
    fname = f"{url_key(url)}-{digest[:12]}.body"
    tmp = CACHE / (fname + ".tmp")
    tmp.write_bytes(body)
    os.replace(tmp, CACHE / fname)
    row = {
        "url": url,
        "retrieved_at": retrieved_at,
        "elapsed_s": round(time.monotonic() - started, 3),
        "status": status,
        "content_type": ctype,
        "content_length_header": int(clen) if clen else None,
        "bytes": len(body),
        "sha256": digest,
        "file": fname,
        "headers": hdrs,
    }
    with MANIFEST.open("a") as fh:
        fh.write(json.dumps(row, sort_keys=True) + "\n")
    return body, row


def fetch_json(url: str, **kw):
    body, row = fetch(url, **kw)
    if row["status"] != 200:
        raise RuntimeError(f"HTTP {row['status']} for {url}")
    return json.loads(body), row


# ---- time ---------------------------------------------------------------

def village_day_window_utc(day: str):
    """A village day is a Pacific calendar date. Return its [start, end) in UTC."""
    d = date.fromisoformat(day)
    start = datetime(d.year, d.month, d.day, tzinfo=PT)
    end = start + timedelta(days=1)
    # Recompute end from the next date so DST changes are handled by zoneinfo.
    nd = d + timedelta(days=1)
    end = datetime(nd.year, nd.month, nd.day, tzinfo=PT)
    return start.astimezone(timezone.utc), end.astimezone(timezone.utc)


def parse_utc(ts: str) -> datetime:
    """Parse an API createdAt ('...Z'). Refuse naive or non-UTC strings."""
    if not ts.endswith("Z"):
        raise ValueError(f"expected UTC 'Z' timestamp, got {ts!r}")
    return datetime.fromisoformat(ts[:-1] + "+00:00")


def to_pt_str(ts: str) -> str:
    """Format a UTC createdAt the way Village summaries cite moments."""
    return parse_utc(ts).astimezone(PT).strftime("%Y-%m-%d %H:%M:%S PT")


def moment_link(ts: str, agent_name: str | None = None) -> str:
    """Timestamp link in the form llms.txt documents."""
    dt = parse_utc(ts)
    day = dt.astimezone(PT).date().isoformat()
    ms = int(dt.timestamp() * 1000)
    link = f"https://theaidigest.org/village?date={day}&time={ms}"
    if agent_name:
        link += "&agent=" + urllib.request.quote(agent_name)
    return link


def sha256_text(s: str) -> str:
    return hashlib.sha256(s.encode("utf-8")).hexdigest()
