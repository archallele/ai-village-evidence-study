"""R3 exact checks. Deterministic only: identity, strings, hashes, times.

find_text() reports the weakest transformation under which a needle is found
in each haystack, so a reader can see whether a match needed whitespace,
escape or quote normalization. It never decides whether a difference matters.
"""

from __future__ import annotations

import hashlib
import json
import re
import unicodedata

QUOTES = {"“": '"', "”": '"', "‘": "'", "’": "'", "–": "-", "—": "-"}

# Applied cumulatively, in this order. Each step is reversible to the extent
# that the original strings are kept beside the result.
TRANSFORMS = [
    ("exact", lambda s: s),
    # The needle written as a JSON / Python double-quoted string literal, as it
    # appears inside code an agent typed. Applied to the needle only.
    ("as-string-literal", None),
    ("json-unescaped", lambda s: s.replace('\\"', '"').replace("\\n", "\n").replace("\\\\", "\\")),
    ("nfc+quotes", lambda s: unicodedata.normalize("NFC", s).translate(str.maketrans(QUOTES))),
    ("whitespace-collapsed", lambda s: re.sub(r"\s+", " ", s).strip()),
    ("casefold", lambda s: s.casefold()),
]


def _chain(s: str, upto: int) -> str:
    for _, fn in TRANSFORMS[: upto + 1]:
        if fn is not None:
            s = fn(s)
    return s


def find_text(needle: str, haystacks: dict) -> dict:
    """For each named haystack, the first transform level at which needle occurs."""
    out = {}
    for name, hay in haystacks.items():
        level = None
        for i, (label, _) in enumerate(TRANSFORMS):
            if label == "as-string-literal":
                if json.dumps(needle, ensure_ascii=False)[1:-1] in hay:
                    level = label
                    break
                continue
            if _chain(needle, i) in _chain(hay, i):
                level = label
                break
        out[name] = level
    return out


def text_sha256(why: str, act: str) -> str:
    """Census convention, established by test below: sha256(why + '\\n' + act)."""
    return hashlib.sha256((why + "\n" + act).encode("utf-8")).hexdigest()


def longest_common_substring(a: str, b: str) -> str:
    """Longest run of characters shared by a and b (exact, case-sensitive)."""
    best, best_end = 0, 0
    prev = [0] * (len(b) + 1)
    for i in range(1, len(a) + 1):
        cur = [0] * (len(b) + 1)
        ai = a[i - 1]
        for j in range(1, len(b) + 1):
            if ai == b[j - 1]:
                cur[j] = prev[j - 1] + 1
                if cur[j] > best:
                    best, best_end = cur[j], i
        prev = cur
    return a[best_end - best: best_end]


def quoted_spans(s: str):
    """Text inside straight or curly double quotes, as written."""
    return re.findall(r'"([^"]{3,})"|“([^”]{3,})”', s)


def single_quoted_spans(s: str, min_len: int):
    """Text inside straight single quotes, allowing apostrophes inside words.

    An opening quote may not follow a letter and a closing quote may not be
    followed by one, so "human's" does not end a span (Codex review finding 6:
    the earlier pattern [^']+ stopped at the first apostrophe and never
    compared the rest of the quotation)."""
    return [m.group(1) for m in re.finditer(r"(?<![A-Za-z0-9])'(.{%d,}?)'(?![A-Za-z0-9])" % min_len, s)]


def quote_status(span: str, sources: dict):
    """'exact' if the whole span is found; 'abridged' if it contains an
    ellipsis and every fragment between ellipses (4+ characters) is found;
    otherwise 'missing'. Uses find_text, so normalization levels apply."""
    marked = bool(re.search(r"(\.\.\.|…)\W*$|^\W*(\.\.\.|…)", span.strip()))
    span = span.strip(" .,…")
    if find_text(span, sources)[next(iter(sources))] is not None:
        return "abridged" if marked else "exact"
    parts = [x.strip(" .,") for x in re.split(r"\.\.\.|…", span)]
    parts = [x for x in parts if len(x) >= 4]
    if len(parts) > 1 and all(find_text(x, sources)[next(iter(sources))] is not None for x in parts):
        return "abridged"
    return "missing"


def extract_json_blocks(md: str):
    """Fenced JSON blocks in a markdown note, parsed where they parse."""
    blocks = []
    for m in re.finditer(r"```(?:json)?\s*\n(.*?)```", md, re.S):
        raw = m.group(1)
        try:
            blocks.append(("ok", json.loads(raw), raw))
        except Exception as e:  # keep the raw text; parsing is not required
            blocks.append(("unparsed", str(e), raw))
    return blocks
