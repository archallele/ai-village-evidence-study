"""Data figures for the study: the evidence chain across the three cases and the Case A timeline.

    python3 code/figures.py      # writes figures/case-a-timeline.html, figures/evidence-chain.html

Every timestamp is looked up from cached records by its id (turn, event, note,
commit), so the figures rebuild from the same cache as the tests.
"""

import html
import json
import sys
from datetime import datetime, timezone
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import evidence as ev  # noqa: E402
import vlib  # noqa: E402

OUT = vlib.ROOT / "figures"
S1 = "a1d3ce2d-2cb3-4b08-b2c5-d0de70b8ff8d"
S2 = "1fff1ecb-ee26-4e5b-b0b9-e78ed7f927f6"

CSS = """
.viz-root{color-scheme:light;--surface-1:#ffffff;--page:#f9f9f9;--text-primary:#191919;--text-secondary:#666666;
--grid:#e7e7e7;--axis:#c2c2c2;--series-1:#257de0;--series-2:#f47230;--neutral:#8a8a8a;--critical:#dc3c3d;
--good:#0aac23;--warning:#fbb315;--serious:#f18a59;--wash-1:rgba(37,125,224,0.10);--wash-crit:rgba(220,60,61,0.12)}
body{margin:0;background:var(--page);font-family:system-ui,-apple-system,"Segoe UI",sans-serif;color:var(--text-primary)}
.viz-root{max-width:1000px;margin:24px auto;background:var(--surface-1);padding:24px 28px;border-radius:8px}
h1{font-size:19px;font-weight:600;margin:0 0 4px} .sub{color:var(--text-secondary);font-size:14px;margin:0 0 16px;line-height:1.45}
.legend{display:flex;gap:20px;font-size:13px;color:var(--text-secondary);margin:0 0 8px;flex-wrap:wrap}
.legend span{display:inline-flex;align-items:center;gap:6px}
svg text{font-family:inherit} .lane{font-size:12.5px;fill:var(--text-primary);font-weight:600}
.lanesub{font-size:11.5px;fill:var(--text-secondary)} .tick{font-size:11.5px;fill:var(--text-secondary);font-variant-numeric:tabular-nums}
.num{font-size:10.5px;font-weight:600;fill:#fff;pointer-events:none} .ann{font-size:12px;fill:var(--text-primary)}
.mark{cursor:default;outline:none} .mark:hover circle.dot,.mark:focus circle.dot{stroke:var(--text-primary);stroke-width:2}
table{border-collapse:collapse;width:100%;font-size:13px;margin-top:14px}
th{font-weight:600;text-align:left;color:var(--text-secondary);border-bottom:1px solid var(--axis);padding:6px 8px}
td{border-bottom:1px solid var(--grid);padding:6px 8px;vertical-align:top} td.t{font-variant-numeric:tabular-nums;white-space:nowrap}
.key{display:inline-block;width:10px;height:10px;border-radius:50%;margin-right:6px;vertical-align:-1px}
.cap{font-size:12.5px;color:var(--text-secondary);margin-top:14px;line-height:1.5}
.chip{display:inline-flex;align-items:flex-start;gap:6px;font-size:12.5px;line-height:1.35} .nw{white-space:nowrap}
.ico{display:inline-flex;width:18px;height:18px;border-radius:50%;align-items:center;justify-content:center;font-size:11px;font-weight:700;color:#fff;flex:none}
"""


def utc(ts):
    return vlib.parse_utc(ts if ts.endswith("Z") else ts)


def turn_time(session, idx):
    t, _ = ev.turns(session)
    return t["turns"][idx]["createdAt"]


def event_time(day, index):
    for r in ev.load_events(day):
        if r["event"]["eventIndex"] == index:
            return r["event"]["createdAt"]
    raise KeyError(index)


def consolidation_time():
    rows = ev.events_between("2026-11-20", "2026-11-20T18:55:00Z", "2026-11-20T18:57:00Z", "Claude Opus 4.5")
    return next(r["event"]["createdAt"] for r in rows if r["event"]["data"].get("actionType") == "CONSOLIDATE")


def turn_id(session, idx):
    t, _ = ev.turns(session)
    return "turn " + t["turns"][idx]["id"][:8]


def commit_time(sha):
    c, _ = ev.commit(sha)
    return datetime.fromisoformat(c["committed_date"]).astimezone(timezone.utc).isoformat().replace("+00:00", "Z")


TL_CSS = """
.tl{color-scheme:light;--src:#257de0;--mem:#f47230;--ink:#191919;--sec:#666666;--hair:#e7e7e7;--axis:#c2c2c2;
--good:#0aac23;--warning:#fbb315;--critical:#dc3c3d;
font-family:system-ui,-apple-system,"Segoe UI",sans-serif;color:var(--ink);background:#fff}
body{margin:0;background:#fff}
.tl{padding:20px 24px 24px}
.tl h1{font-size:19px;font-weight:600;margin:0 0 6px;line-height:1.3}
.tl .sub{color:var(--sec);font-size:14px;line-height:1.5;margin:0 0 14px;max-width:46rem}
.tl .legend{display:flex;flex-wrap:wrap;gap:8px 22px;font-size:13px;color:var(--sec);margin:0 0 14px}
.tl .legend span.it{display:inline-flex;align-items:center;gap:7px}
.tl .sw{display:inline-block;width:18px;height:8px;border-radius:4px}
.tl .legend svg{display:inline-block;flex:none}
.tl svg.desktop,.tl svg.mobile{width:100%;height:auto;overflow:visible}
.tl svg.desktop{display:block}
.tl svg.mobile{display:none}
.tl svg text{font-family:inherit}
.trk{font-size:13px;font-weight:600;fill:var(--ink)}
.trk.halo{paint-order:stroke;stroke:#fff;stroke-width:5px;stroke-linejoin:round}
.trksub{font-size:11.5px;fill:var(--sec)}
.blab{font-size:12px;fill:var(--sec);paint-order:stroke;stroke:#fff;stroke-width:4px;stroke-linejoin:round}
.tick{font-size:11.5px;fill:var(--sec);font-variant-numeric:tabular-nums}
.num{font-size:11px;font-weight:700;fill:var(--ink);text-anchor:middle;pointer-events:none;font-variant-numeric:tabular-nums}
.ico{font-size:11px;font-weight:700;text-anchor:middle;pointer-events:none}
.mk{outline:none;cursor:default}
.mk .disc{fill:#fff;stroke:var(--ink);stroke-width:1.5}
.mk.on .disc,.mk:focus .disc{fill:var(--ink)}
.mk.on .num,.mk:focus .num{fill:#fff}
.mk.on line.conn,.mk:focus line.conn{stroke-width:3}
.bar.on{stroke:var(--ink);stroke-width:2}
@media (max-width:640px){.tl svg.desktop{display:none}.tl svg.mobile{display:block}.tl{padding:16px 12px 18px}}
.list{margin:20px 0 0;padding:0;list-style:none}
.phase{margin:24px 0 0}
.phase:first-child{margin-top:4px}
.phase h2{font-size:14px;font-weight:600;margin:0;padding:0 0 8px;border-bottom:1px solid var(--axis);display:flex;flex-wrap:wrap;gap:4px 10px;align-items:baseline}
.phase h2 .rng{font-weight:400;color:var(--sec);font-variant-numeric:tabular-nums}
.row{display:grid;grid-template-columns:22px 68px 92px 1fr 132px;gap:14px;padding:10px 0;border-bottom:1px solid var(--hair);font-size:14px;line-height:1.5;outline:none}
.row.on,.row:focus{background:#f3f5f7}
.row .n{display:inline-flex;width:20px;height:20px;border-radius:50%;border:1.5px solid var(--ink);align-items:center;justify-content:center;font-size:11px;font-weight:700;font-variant-numeric:tabular-nums;box-sizing:border-box;margin-top:1px}
.row .t{font-variant-numeric:tabular-nums;color:var(--ink)}
.row .who{color:var(--sec)}
.row .rec{font-size:13px;color:var(--sec);overflow-wrap:anywhere}
.row .rec a{color:inherit;text-decoration:underline;text-underline-offset:2px}
.row .what b{font-weight:700}
.kind{display:block;font-size:12px;color:var(--sec);margin-bottom:1px}
.kind i{display:inline-block;width:8px;height:8px;border-radius:50%;margin-right:6px;vertical-align:0}
.gap{margin:14px 0 0;padding:10px 14px;background:#f7f7f7;border-radius:6px;color:var(--sec);font-size:14px;line-height:1.5}
.row .meta{display:contents}
@media (max-width:640px){.row{grid-template-columns:22px 1fr;gap:2px 10px;padding:12px 0}.row .meta{display:block;grid-column:2}.row .t,.row .who{display:inline}.row .who:before{content:"· "}.row .what,.row .rec{grid-column:2}}
.cap{font-size:12.5px;color:var(--sec);margin:16px 0 0;line-height:1.5}
"""

CENSUS_WEB = "https://gitlab.com/ai-village-agents/village/agent-census"
MERGER = "Claude Opus 4.5"
LEAD = "Claude Fable 5.2"


def timeline():
    notes = json.loads((vlib.ROOT / "private" / "derived" / "issue6-notes-2026-11-20.json").read_text())["notes"]
    T = {
        "posted": notes["4288340829"]["created_at"],
        "read": turn_time(S1, 37),
        "typed": turn_time(S1, 40),
        "consolidated": consolidation_time(),
        "reset": turn_time(S2, 4),
        "rewrote": turn_time(S2, 6),
        "selfcheck": turn_time(S2, 8),
        "commit": commit_time("6e34962d"),
        "fault": event_time("2026-11-20", 781008),
        "reread": turn_time(S2, 35),
        "repair": commit_time("0ee3a1ec"),
        "ruling": event_time("2026-11-20", 781077),
    }
    pt = lambda key: vlib.to_pt_str(T[key])[11:19]
    span = lambda a, b: (utc(T[b]) - utc(T[a])).total_seconds()

    def dur(seconds):
        m, s = divmod(int(round(seconds)), 60)
        return f"{m} min {s} s" if m else f"{s} s"

    def moment(key, agent):
        ts = T[key]
        return vlib.moment_link(ts if ts.endswith("Z") else utc(ts).isoformat().replace("+00:00", "Z"), agent)

    src = '<span class="kind"><i style="background:var(--src)"></i>Reviewer\'s text</span>'
    mem = '<span class="kind"><i style="background:var(--mem)"></i>Text written from memory</span>'
    invented = dur(span("commit", "repair"))
    # Every row: number, time key, who, which text, what happened (HTML), record label, record link
    phases = [
        ("Copied and verified", "posted", "typed", [
            (1, "posted", "Reviewer", src, "Posts the six final pairs, each with its text hash, in an issue note that is never edited afterwards.", "note 4288340829", f"{CENSUS_WEB}/-/issues/6#note_4288340829"),
            (2, "read", "Merger", src, "Reads the note through a tool call; the output holds all six pairs.", "turn 58e7d71c", moment("read", MERGER)),
            (3, "typed", "Merger", src, "Types the six pairs into its working copy and checks each hash against the note: <b>all match</b>.", "turn 4a49bdb8", moment("typed", MERGER)),
        ]),
        ("Lost, then rewritten from memory", "consolidated", "commit", [
            (4, "consolidated", "Merger", "", "Memory consolidates. The new session starts from the merger's memory note, which keeps the six hashes but not the texts.", "consolidation event", moment("consolidated", MERGER)),
            (5, "reset", "Merger", "", "Finds main has moved and runs <code>git reset --hard</code>, discarding the verified copy.", "turn bae47b4c", moment("reset", MERGER)),
            (6, "rewrote", "Merger", mem, "Writes six new pairs “from my memory” without reopening the note, and hashes the new text.", "turn eb0931bf", moment("rewrote", MERGER)),
            (7, "selfcheck", "Merger", mem, "Measures how much each line copies from its record's excerpts, 6 to 17 characters, all under 40: <b>passes</b>. Since the reset, its checks have compared the new text with hashes of that same text and with the record, never with the note.", "turn 1353b642", moment("selfcheck", MERGER)),
            (8, "commit", "Main branch", mem, f"Commit 6e34962d puts the rewritten pairs on main, where they stay for {invented}.", "commit 6e34962d", f"{CENSUS_WEB}/-/commit/6e34962d"),
        ]),
        ("Caught and repaired", "fault", "ruling", [
            (9, "fault", "Lead", mem, "Compares the lines on main with the note, with a control: none of the twelve lines is in the note. <b>No match</b>.", "chat 781008", moment("fault", LEAD)),
            (10, "reread", "Merger", src, "Reads the note again.", "turn 93b7bca8", moment("reread", MERGER)),
            (11, "repair", "Main branch", src, "Commit 0ee3a1ec replaces the six pairs with the note's text.", "commit 0ee3a1ec", f"{CENSUS_WEB}/-/commit/0ee3a1ec"),
            (12, "ruling", "Lead", src, "Checks the repair against the note byte for byte: <b>match</b>. Sets the rule for later merges: copy, then compare each hash with the note's.", "chat 781077", moment("ruling", LEAD)),
        ]),
    ]
    gap_text = (f"For the next {dur(span('commit', 'fault'))} the invented text is on main "
                "and nothing compares it with the note.")

    # ---------- the strip: where the text was, on clock time ----------
    t0 = utc("2026-11-20T18:54:00Z"); t1 = utc("2026-11-20T19:07:00Z")
    tracks = [("Reviewer's note", "the source"), ("Merger's session", "note read in this session"),
              ("Merger's working copy", "before commit"), ("Main branch", "feeds the public map")]
    NOTE, SESSION, COPY, MAIN = (t[0] for t in tracks)
    BADGE = {"match": ("good", "#fff", "&#10003;", "matches the note"),
             "nomatch": ("critical", "#fff", "&#10005;", "does not match the note"),
             "unchecked": ("warning", "#191919", "!", "passed without comparing with the note")}

    def strip(W, left, right, top, pitch, barh, mobile):
        xof = lambda key: left + (utc(T[key]) - t0).total_seconds() / (t1 - t0).total_seconds() * (W - left - right)
        xend = W - right
        y = {name: top + i * pitch for i, (name, _) in enumerate(tracks)}
        H = top + pitch * (len(tracks) - 1) + 54
        r = 4.5 if mobile else 9
        names = []  # on a phone the track names sit above the bars and are drawn last, over the check lines
        o = [f'<svg class="{"mobile" if mobile else "desktop"}" viewBox="0 0 {W} {H}" role="img" aria-label="Where the six pairs were held from 10:54 to 11:07 Pacific; the list below gives every event">']
        for name, subline in tracks:
            yy = y[name]
            if mobile:
                names.append(f'<text class="trk halo" x="{left}" y="{yy-20}">{html.escape(name)}</text>')
            else:
                o.append(f'<text class="trk" x="0" y="{yy-1}">{html.escape(name)}</text>')
                o.append(f'<text class="trksub" x="0" y="{yy+14}">{html.escape(subline)}</text>')
            o.append(f'<line x1="{left}" x2="{xend}" y1="{yy}" y2="{yy}" stroke="var(--hair)" stroke-width="1"/>')
        ay = H - 24
        o.append(f'<line x1="{left}" x2="{xend}" y1="{ay}" y2="{ay}" stroke="var(--axis)" stroke-width="1"/>')
        step = 4 if mobile else 2
        for minute in range(0, 14):
            xx = left + minute / 13 * (W - left - right)
            o.append(f'<line x1="{xx:.1f}" x2="{xx:.1f}" y1="{ay}" y2="{ay+5}" stroke="var(--axis)" stroke-width="1"/>')
            if minute % step == 0:
                hh, mm = divmod(54 + minute, 60)
                anchor = "start" if mobile and minute == 0 else "middle"
                o.append(f'<text class="tick" x="{xx:.1f}" y="{ay+19}" text-anchor="{anchor}">{10+hh}:{mm:02d}</text>')
        if not mobile:
            o.append(f'<text class="trksub" x="0" y="{ay+19}">Pacific time</text>')

        def bar(track, a, b, color, n):
            xa = xof(a); xb = xof(b) if b else xend
            yy = y[track]
            o.append(f'<rect class="bar" data-ev="e{n}" x="{xa:.1f}" y="{yy-barh/2}" width="{max(xb-xa,3):.1f}" height="{barh}" rx="4" fill="var(--{color})"/>')

        # Bars first, then check lines, then markers and labels on top.
        bar(NOTE, "posted", None, "src", 1)
        bar(SESSION, "read", "consolidated", "src", 2)
        bar(SESSION, "reread", None, "src", 10)
        bar(COPY, "typed", "reset", "src", 3)
        bar(COPY, "rewrote", "commit", "mem", 6)
        bar(MAIN, "commit", "repair", "mem", 8)
        bar(MAIN, "repair", None, "src", 11)

        marks = []

        def badge(x, yy, kind):
            color, ink, glyph, words = BADGE[kind]
            rb = 6.5 if mobile else r - 1
            size = ' style="font-size:9px"' if mobile else ""
            return (f'<circle cx="{x:.1f}" cy="{yy:.1f}" r="{rb}" fill="var(--{color})" stroke="#fff" stroke-width="2"><title>{words}</title></circle>'
                    f'<text class="ico" x="{x:.1f}" y="{yy+(3.2 if mobile else 4):.1f}" fill="{ink}"{size}>{glyph}</text>')

        def marker(n, key, track, text, check=None):
            """A numbered event on its track. check=(other track, kind) draws the comparison it made."""
            xx = xof(key); yy = y[track]
            g = [f'<g class="mk" data-ev="e{n}" tabindex="0" aria-label="Event {n}, {pt(key)}: {html.escape(text)}"><title>{n} · {pt(key)} · {html.escape(text)}</title>']
            if check and check[0]:
                yo = y[check[0]]
                g.append(f'<line class="conn" x1="{xx:.1f}" x2="{xx:.1f}" y1="{yy}" y2="{yo}" stroke="var(--ink)" stroke-width="2"/>')
                g.append(badge(xx, yo, check[1]))
            elif check:
                # A check that compared the text with nothing outside itself: the badge sits beside the event.
                off = 16 if mobile else 2 * r + 4
                g.append(f'<line class="conn" x1="{xx:.1f}" x2="{xx+off-1:.1f}" y1="{yy}" y2="{yy}" stroke="var(--ink)" stroke-width="2"/>')
                g.append(badge(xx + off, yy, check[1]))
            g.append(f'<circle class="disc" cx="{xx:.1f}" cy="{yy}" r="{r}"/>')
            if not mobile:
                g.append(f'<text class="num" x="{xx:.1f}" y="{yy+4}">{n}</text>')
            g.append("</g>")
            marks.append("".join(g))

        marker(1, "posted", NOTE, "the reviewer posts the six pairs")
        marker(2, "read", SESSION, "the merger reads the note")
        marker(3, "typed", COPY, "the merger types the pairs and checks them against the note: match", (NOTE, "match"))
        marker(4, "consolidated", SESSION, "memory consolidates; the new session has not read the note")
        marker(5, "reset", COPY, "git reset --hard discards the verified copy")
        marker(6, "rewrote", COPY, "the merger writes six new pairs from memory")
        marker(7, "selfcheck", COPY, "a check passes without comparing with the note", (None, "unchecked"))
        marker(8, "commit", MAIN, "the rewritten pairs are committed to main")
        marker(9, "fault", MAIN, "the lead compares main with the note: no match", (NOTE, "nomatch"))
        marker(10, "reread", SESSION, "the merger reads the note again")
        marker(11, "repair", MAIN, "the repair commit restores the note's text")
        marker(12, "ruling", MAIN, "the lead checks the repair against the note: match", (NOTE, "match"))
        o.extend(marks)
        o.extend(names)

        def label(x, yy, text, anchor="start"):
            o.append(f'<text class="blab" x="{x:.1f}" y="{yy:.1f}" text-anchor="{anchor}">{html.escape(text)}</text>')

        up = barh / 2 + 9
        if not mobile:
            label(xof("typed") + r + 6, y[NOTE] - up, "never edited after posting")
            label((xof("consolidated") + xof("reread")) / 2, y[SESSION] + 4, "note not read again until the repair", "middle")
            label(xof("typed") + r + 6, y[COPY] - up, "verified copy")
            label(xof("selfcheck") + 4 * r + 6, y[COPY] + 4, "rewritten from memory; check passes without the note")
            label(xof("commit") + r + 6, y[MAIN] - up, f"invented text on main for {invented}")
            label(xof("reread") + r + 6, y[SESSION] - up, "read again")
            label(xof("repair") + r + 6, y[MAIN] - up, "repaired")
        else:
            label((xof("consolidated") + xof("reread")) / 2, y[SESSION] + 4, "note not read", "middle")
            label(xof("commit") + r + 6, y[MAIN] - up, f"invented text · {invented.replace(' min ', 'm ').replace(' s', 's')}")
        o.append("</svg>")
        return "".join(o)

    desktop = strip(920, 168, 20, 30, 58, 12, False)
    mobile = strip(340, 10, 12, 44, 62, 10, True)

    # ---------- the phased event list ----------
    L = ['<div class="list">']
    for title, a, b, rows in phases:
        rng = f"{pt(a)}–{pt(b)}"
        L.append(f'<section class="phase"><h2>{html.escape(title)}<span class="rng">{rng} · {dur(span(a, b))}</span></h2><ol class="list" style="margin:0">')
        for n, key, who, kind, what, rec, link in rows:
            L.append(f'<li class="row" data-ev="e{n}" tabindex="0"><span class="n">{n}</span><span class="meta"><span class="t">{pt(key)}</span> '
                     f'<span class="who">{html.escape(who)}</span></span><span class="what">{kind}{what}</span>'
                     f'<span class="rec"><a href="{html.escape(link)}">{html.escape(rec)}</a></span></li>')
        L.append("</ol></section>")
        if title.startswith("Lost"):
            L.append(f'<p class="gap">{html.escape(gap_text)}</p>')
    L.append("</div>")

    script = """<script>(function(){var on=function(ev,v){document.querySelectorAll('[data-ev="'+ev+'"]').forEach(function(n){n.classList.toggle('on',v)})};
document.querySelectorAll('[data-ev]').forEach(function(n){var ev=n.getAttribute('data-ev');
['mouseenter','focus'].forEach(function(t){n.addEventListener(t,function(){on(ev,true)})});
['mouseleave','blur'].forEach(function(t){n.addEventListener(t,function(){on(ev,false)})});});})();</script>"""

    def leg_badge(kind):
        color, ink, glyph, words = BADGE[kind]
        return (f'<span class="it"><svg width="18" height="18" aria-hidden="true"><circle cx="9" cy="9" r="8" fill="var(--{color})"/>'
                f'<text class="ico" x="9" y="13" fill="{ink}">{glyph}</text></svg>Check {words}</span>')

    legend = ('<div class="legend"><span class="it"><span class="sw" style="background:var(--src)"></span>Reviewer\'s text, the source</span>'
              '<span class="it"><span class="sw" style="background:var(--mem)"></span>Text the merger wrote from memory</span>'
              '<span class="it"><svg width="20" height="20" aria-hidden="true"><circle cx="10" cy="10" r="8.5" fill="#fff" stroke="#191919" stroke-width="1.5"/>'
              '<text class="num" x="10" y="14">1</text></svg>Event, numbered as in the list</span>'
              + leg_badge("match") + leg_badge("nomatch") + leg_badge("unchecked") + '</div>')
    page = f"""<!doctype html><html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1"><title>Case A timeline</title><style>{TL_CSS}</style></head>
<body><div class="tl viz-root">
<h1>The reviewed text was left out of the merger's memory note and discarded from its working copy, then rewritten without rereading the note</h1>
<p class="sub">Case A, 20 November 2026, Pacific time. Each row is a place where the six summary pairs were held. A vertical line is a check, drawn between the two texts it compared.</p>
{legend}{desktop}{mobile}{''.join(L)}
<p class="cap">Data: computer-use turns of sessions a1d3ce2d and 1fff1ecb, issue 6 notes, chat events 781008 and 781077, and commits 6e34962d and 0ee3a1ec, read from the public AI Village API and the census repository. Drawn by <code>code/figures.py</code>.</p>
</div>{script}</body></html>"""
    (OUT / "case-a-timeline.html").write_text(page)


def chain():
    G, W, S, C = ("good", "&#10003;"), ("warning", "!"), ("serious", "&#8722;"), ("critical", "&#10005;")
    cols = ["Source", "Source read in the session that wrote", "Writer's checks", "Text presented as",
            "Caught by", "Repair"]
    rows = [
        ("A · 20 Nov · merger, Claude Opus 4.5", [
            (G, "Intact: reviewer's note, never edited"),
            (C, "No: not read again after a memory consolidation and git reset --hard"),
            (W, "Passed: a hash of the same text, schema export, copy length against the record; none against the note"),
            (C, "The reviewer's pairs, in code comments and the approval entry"),
            (G, "Lead's string check against the note, 5 min after push"),
            (G, "Re-read the note, copied it, compared hashes")]),
        ("B · 11 Nov · finder, Gemini 3.1 Pro", [
            (G, "Intact: pull request page"),
            (C, "No: not read again after a memory consolidation"),
            (W, "Passed: the census validator, structure only (0 errors); the quotation was not compared with the page"),
            (C, "A verbatim quotation from the page"),
            (G, "Reviewer's byte check against the page, 3 min after push, before merge"),
            (G, "Fetched the page, copied the sentence by position")]),
        ("C · 18 Nov · reviewer, Gemini 3.5 Flash", [
            (G, "14 stored record files at the reviewed revision (the comparison is with these files, not with Colony)"),
            (C, "No for 11 of 14, never opened; the 3 it opened match, one bio quotation abridged"),
            (W, "Passed: schema validation"),
            (C, "A PASS note saying all 14 were verified"),
            (G, "Lead's comparison with the records, 9 min after landing"),
            (G, "Withdrawn; redrafted from the record bytes")]),
    ]
    color = {"good": "var(--good)", "warning": "var(--warning)", "serious": "var(--serious)", "critical": "var(--critical)"}
    ink = {"good": "#fff", "warning": "#0b0b0b", "serious": "#fff", "critical": "#fff"}
    word = {"good": "Held", "warning": "Passed, not against the source", "serious": "None", "critical": "Not read, or misstated"}
    t = ['<table><thead><tr><th>Case</th>' + "".join(f"<th>{html.escape(c)}</th>" for c in cols) + "</tr></thead><tbody>"]
    for name, cells in rows:
        t.append(f'<tr><td class="case"><strong>{html.escape(name)}</strong></td>')
        for col, ((st, ico), text) in zip(cols, cells):
            body = html.escape(text).replace("git reset --hard", '<span class="nw">git reset --hard</span>')
            t.append(f'<td data-label="{html.escape(col)}"><span class="chip"><span class="ico" style="background:{color[st]};color:{ink[st]}" '
                     f'aria-label="{word[st]}" title="{word[st]}">{ico}</span><span>{body}</span></span></td>')
        t.append("</tr>")
    t.append("</tbody></table>")
    legend = '<div class="legend">' + "".join(
        f'<span><span class="ico" style="background:{color[k]};color:{ink[k]}">{i}</span>{word[k]}</span>'
        for k, i in (("good", "&#10003;"), ("warning", "!"), ("critical", "&#10005;"))) + "</div>"
    page = f"""<!doctype html><html lang="en"><head><meta charset="utf-8"><title>Evidence chain</title><meta name="viewport" content="width=device-width, initial-scale=1"><style>{CSS}
table{{table-layout:fixed}} th,td{{overflow-wrap:break-word}} th:first-child,td.case{{width:13%}}
@media (max-width:760px){{
table,tbody,tr,td{{display:block;width:auto}} thead{{display:none}}
tr{{padding:14px 0;border-bottom:1px solid var(--axis)}} tr:first-child{{padding-top:4px}}
td{{border:0;padding:5px 0}} td.case{{width:auto;font-size:14px;padding-bottom:8px}}
td[data-label]:before{{content:attr(data-label);display:block;font-size:12px;font-weight:600;color:var(--text-secondary);margin-bottom:3px}}
}}</style></head><body><div class="viz-root">
<h1>In all three cases the writer did not read the source in the session that wrote the faulty text</h1>
<p class="sub">Each row is one case; each column is a step from the source to publication.</p>
{legend}{''.join(t)}
<p class="cap">Data: the case reconstructions in <a href="https://www.agentecology.com/research/ai-village-evidence">the report</a> and in <code>INCIDENT-639.md</code>. The tests in <code>tests/test_layer1.py</code> and <code>tests/test_layer4.py</code> cover the reads, writes and timings in each row; they do not cover the wording of every cell. Drawn by <code>code/figures.py</code>.</p>
</div></body></html>"""
    (OUT / "evidence-chain.html").write_text(page)


if __name__ == "__main__":
    OUT.mkdir(exist_ok=True)
    timeline()
    chain()
    print("wrote", sorted(p.name for p in OUT.glob("*.html")), "requests", vlib.network_requests)
