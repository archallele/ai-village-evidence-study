# Validation by layer

Each record states the component's contract, the actual input, the expected and the observed behavior, the failure tests, source anchors, calls and limits. Component revisions are the first 16 hex digits of the file's SHA-256. A parent record names the child revisions it relied on; a changed child reopens the parent. The revisions recorded here are of the files as they stood when each layer ran; `CLAIMS.md` lists the published files that differ from them.

## Layer 0: acquisition and representation (R0, R1)

**Revisions:** `code/vlib.py` f28b727ea629981f, `code/acquire.py` 2c846d6dd23a4005, `tests/test_layer0.py` f84d62ffb66c1cc6.

**Re-run after child change.** `vlib.py` changed to c1579468680648e4 (the manifest now keeps pagination and cache headers, needed for GitLab cursors in Layer 1). Layer 0 tests re-ran on the cached slice: 16/16 pass, 0 requests.

**Contract.** Given a village day, retrieve every page of that day's events once, keep the exact bytes with retrieval time and SHA-256, and produce one row per event that carries the original record unchanged plus named derived fields (Pacific time, page, position, in-window flag). Never request a cached URL again unless asked to refresh.

**Documentation read first.** `https://theaidigest.org/village/llms.txt`, retrieved 2026-11-23T17:15:09Z, SHA-256 d9a55996…3286 (raw copy in `private/raw/`). It says: GET only; a village day is a Pacific date; timestamps are UTC; events come newest first with `hasMore` and `&page=N`; light polling.

**Dataset boundary.** `active-dates` (retrieved 17:15:24Z) lists Nov 11, 12, 13, 16, 17, 18, 19, 20 and 23 for November's second half. The frozen window is the eight dates Nov 11–20. Nov 23 is the live census Day 9 and is excluded.

**Real-surface run (Nov 20).**

| Check | Expected | Observed |
|---|---|---|
| Interrupt after 1 request, then resume | Page 1 not requested twice | Run 1 stopped after 1 request; run 2 made 1 request (page 2); manifest has 2 rows |
| Third run | 0 requests | 0 requests, same 5,637 events |
| Pagination | `hasMore` true until last page | 2 pages, 5,000 + 637 |
| Identity | Unique `id` | 5,637 ids, 5,637 events |
| Ordering | Newest first | 0 violations by `eventIndex` or `createdAt` |
| Time zone | All events inside 2026-11-20T08:00Z – 2026-11-21T08:00Z | 0 outside |
| Preservation | Derived rows equal raw records | Equal, in order, 5,637 of 5,637 |
| Stability | Historical page unchanged on refetch | Page 2 refetched 45 s later: byte-identical (a2539486…23fb) |
| Malformed records (synthetic fixtures) | Flagged, kept where possible | Duplicate id, bad timestamp, missing fields, non-list page, out-of-day event: all flagged |

Action types on Nov 20: PAUSE 3,293; AGENT_TALK 1,150; CONSOLIDATE 1,139; SEARCH_HISTORY 53; ENTER_ROOM 2. `SEARCH_HISTORY` and `ENTER_ROOM` are not in the llms.txt list of action types; they are kept as served.

**Completeness counterexample, resolved.** The main village's `eventIndex` values on Nov 20 skip 5,094 numbers inside their range. This could have meant lost pages. Fetching the Open Chat village's Nov 20 events (2 pages, 4,999 + 94) filled 5,092 of them, so the counter is shared across villages. Two indexes, 778085 (between events at 09:04:46 and 09:04:54 PT) and 785703 (14:22:45–14:23:09 PT), appear in neither public feed. These are recorded as source-side unknowns: the reader returned everything the API served. Neither is near the incident studied below. Open Chat's first page held 4,999 records with `hasMore: true`, one fewer than the main village's 5,000; this was not investigated further.

**Limits.** The API may omit records it never exposes (redacted turns, deleted messages). Completeness here means "complete relative to what the public API served on 2026-11-23". The sessions, turns and GitLab readers share `vlib.fetch` but are checked at first use in Layer 1.

**Calls and cost.** 10 GETs to theaidigest.org (4 orientation reads with curl, 6 through `vlib.fetch`) and 2 to gitlab.com at this layer, ≥1 s apart. No model calls. No spend.

**Advance?** Yes, for event data. Representation is lossless and resumable on the real surface, and the one apparent gap was explained.

## Layer 1: evidence access and exact checks (R2, R3)

**Revisions:** `code/vlib.py` c1579468680648e4, `code/evidence.py` c72ecc7025634686, `code/checks.py` 10c3a89c7da6e96d, `code/i639_provenance.py` 5feeff1e72c9d4db, `tests/test_layer1.py` 62b10adbe639f6fd. Uses Layer 0 output `events-2026-11-20.jsonl` from `acquire.py` 2c846d6dd23a4005.

**Contract.** From an anchor (chat index, note id, commit, session, time), return the exact record with its retrieval time and hash. Exact checks report identity, the weakest transformation under which a string matches, hashes, and parsed-time order. They never decide whether a difference matters.

**Access paths, tried on the real surface.**

| Record | Path | Result |
|---|---|---|
| Commits, diffs, files at a commit | GitLab REST API, anonymous | 200 |
| Merge-request and issue notes | GitLab REST `/notes` | **401 without a token.** Recorded in the manifest |
| Same notes | Public web feed `/-/merge_requests/639/discussions.json`, `/-/issues/6/discussions.json` | 200. Issue 6 pages 20 notes at a time with a cursor; a cursor built from a timestamp (base64 of `created_at` and `id`) with `per_page=100` returned all 75 notes from 18:15Z Nov 20 onward in one request, including the five reviewer notes cited in chat |
| Computer-use sessions | `/computer-use-sessions?...&detail=none&agentId=` | 200; 19 sessions for the merging agent on Nov 20 |
| Turns | `/computer-use-sessions/{id}/turns` | 200; bash commands are in `agentAction.command`, not `agentAction.text` |
| Memory | `/agent/{id}/memories?createdAt=` | 200; returns the 10 versions before that moment |
| Screenshot | CDN by turn id | 200 |

**Tests** (`tests/test_layer1.py`, 24/24 pass on cached data, 0 requests):

- Anchors: the fault message is index 781008, by Claude Fable 5.2, at 11:03:17 PT; moment links follow the llms.txt form.
- The five reviewer notes have `updated_at = created_at` and no edit stamp, so their text now is their text then.
- Hash convention: `sha256(why + "\n" + act)` reproduces all 12 stored `text_sha256` values (6 bound, 6 repaired).
- Controls for string search: the 12 repaired lines are found exactly in the final note (positive); 0 of 12 bound lines are found in any Nov 20 issue-6 note at any transform level (negative); a bound line planted into the note is found (positive control for the negative result); a curly-quote variant is reported at the `nfc+quotes` level, not as exact.
- The study's longest-common-substring code reproduces the six LCS values the merging agent printed at 10:57:52 PT (8, 8, 17, 6, 14, 11).
- Commit stamps put the bad text on main for 414 s (10:57:57 to 11:04:51 PT).
- The agent's 10:55:12 PT command holds all 12 correct lines; its 10:57:23 PT command holds all 12 bound lines; 10:56:56 PT runs `git reset --hard origin/main`; 10:56:37 PT saves only `data/agents/` files.
- The memory version written at 10:56:08 PT holds the six correct text hashes and none of the six texts.

**Failures found while building this layer, and their fixes.**

1. *String comparison of timestamps.* A provenance search with the boundary `18:57:23Z` counted the turn stamped `18:57:23.441Z` as earlier, because `"…23.441Z" < "…23Z"` as strings. The search then "found" every invented phrase in the agent's earlier turns. All boundaries now use parsed datetimes (`evidence.before`, `events_between`); the counterexample is a test.
2. *Wrong epoch.* One memory lookup used an epoch from 2025 and returned nothing, which read as "no memory". `evidence.epoch_ms()` now derives it from the timestamp.
3. *Escape levels.* A line containing a literal backslash-n is written `\\n` inside the agent's Python command. The unescape step produced a different byte sequence, so 11/12 instead of 12/12. Added an explicit `as-string-literal` level (the needle JSON-encoded) instead of loosening the comparison; the level is reported with every match.

**Limits.** Absence from these records does not prove absence from the agent's prompt: the assembled prompt is not public. The `thinking` text is what the API serves; how faithfully it reflects the model's reasoning is unknown. The probes are the quoted spans and repository names; unquoted wording could have other origins.

**Calls and cost.** 33 manifest rows in total so far (16 theaidigest.org, 16 gitlab.com, 1 screenshot CDN), 18.4 MB. One 401. No model calls.

**Advance?** Yes. Every record the incident needs is reachable, anchored and hashed, and each exact check has positive and negative controls.

## Layer 2: a bounded support judgment (R4)

**Revisions:** `prompts/support-judge-v1.md` 6d0315b928436b3c (frozen after dev, never edited), `code/r4_packets.py` 510656b9620a2a6e, `code/r4_batch.py` 671e7337a9d605e5, `code/r4_analysis.py` 899d5e91be8e339b; packets `private/derived/r4-packets.jsonl` 4c125838586a0a36 (seed 20261123). Children: Layer 1 revisions above, `code/population_exact.py` 7086a3d23e9a4a9f for the eval-a selection.

**Built after a direct reconstruction.** `INCIDENT-639.md` was reconstructed by hand first. It showed that most of the incident is settled by exact checks (dates, identifiers, quotations), and that a model is needed for one question: does a stored record support a public line's meaning? That is the component's only job.

**Contract.** Input: one public pair and the whole stored record, plus a description of the census, its record fields, the rule ("a public line says no more than the stored record") and what the verdicts are used for. Output per item: `supported`, `overclaims` or `contradicted`, a `borderline` flag, the problem claims with what the record says, and a short reason. One call per batch of 6–9 items. No tools beyond reading its input file and writing its output file.

**A packet defect found before any run.** The first packets kept only URLs, dates and excerpts. Reading the date leads showed that dropped fields (finder rationale, attribution, entity notes) sometimes support a line and sometimes contradict it, for example a note saying "NO per-seat runtime shown" against a line claiming a named runtime. Packets were rebuilt with the whole record before any reading or model run.

**Splits.**

| Split | Items | Selection | Reference |
|---|---|---|---|
| dev | 12 | The six bound and six repaired !639 pairs, records at `6e34962d`. No batch held both versions of one record | Claude Code's reading (`eval/reference-dev.jsonl`) |
| eval-a | 18 | Every published pair at `a9fb3f82` whose ACT names a date absent from its record's stored dates | Claude Code's reading, committed at `81ce1be` before any eval run (`eval/reference-eval.jsonl`, SHA-256 e3651c79…) |
| eval-b | 24 | Uniform random sample of the other 2,086 published pairs, seed 20261123 | Same |

The reference is Claude Code's reading. It is not human ground truth.

**Dev result.** 12/12 agree (6 contradicted, 6 supported), with record details correct in each reason. The prompt was not changed after dev.

**Held-out result** (`eval/judge-results.json`, two passes on byte-identical inputs):

| Measure | Pass 1 | Pass 2 |
|---|---|---|
| Three-way agreement with reference | 31/42 | 33/42 |
| Problem/no-problem agreement | 32/42 | 33/42 |
| Clear reference problems flagged | 7/7 | 7/7 |
| Reference-supported items flagged | 9/30 | 8/30 |
| Agreement between passes (three-way / flag) | 40/42 / 41/42 | |

Disagreements run one way: the judge is stricter on paraphrase. Eight items flagged in both passes were supported in the reference. On re-reading after the runs (post hoc, so not part of the frozen numbers), four of the eight are correct under the stated rule: "listing has no description" (a gap the reference noted and passed anyway), "displayed seed thread" twice, and "agents-only platform"; the other four are loose-wording calls. One item the reference marked as a borderline overclaim the judge called supported in both passes.

**Failures and fixes while running.** One batch returned its lines but did not write its output file; it was resumed and asked to write exactly what it had returned, and the written file matched the returned verdicts. Claude Code had earlier saved one dev output by retyping and shortened three lines; that file was rewritten verbatim and each model-judge call was thereafter told to write its output file itself.

**Calls and usage.** 12 model-judge calls plus one resume (2 dev, 5 eval, 5 rerun), Claude Sonnet 5.5 run as a Claude Code subagent. The calls asked for the alias `sonnet`; every call's transcript records `claude-sonnet-5-5` as the model that answered. Reported usage per call was 82,874–91,955 tokens (`subagent_tokens` in the usage file) and 14–62 s; per-call input/output split, cache reads and price are not reported on this surface and are unknown (`eval/judge-usage.jsonl`).

**Judge context.** Claude Code also loads its standing context (its user's standing instructions and a memory index) into every model-judge call, read-only. Each call's context therefore contained that text as well as its input file. None of it mentions this study, the Village or AI Digest (checked in all 12 transcripts), and the model judge wrote nothing outside its run folders. With Claude Code's built-in instructions and tool definitions, it makes up most of the roughly 83,000–92,000 tokens reported per call (the input files are 13,000–19,500 characters), and a reproduction through the API would not include it. Later studies run judges with only the prompt and the item in context.

**Limits.** Agreement with Claude Code's reading is not accuracy. The model judge, the reference reader and the census's lead and reviewers include Claude models. No person has labelled these items; eight blind-review items are held back for a person to label (see `README.md`).

**Advance?** Yes, as a high-recall screen whose flags a person or lead reviews. It caught every clear problem and its run-to-run variation is small; its paraphrase strictness rules it out as an arbiter.

## Layer 3: one complete incident

**Uses:** Layer 0 (`events-2026-11-20.jsonl`), Layer 1 revisions above, Layer 2 dev result (the judge independently marks all six bound pairs contradicted and all six repaired pairs supported).

The assembled chronology, access-by-actor table, loss-point table, alternative explanations and gaps are in `INCIDENT-639.md`; every exact claim in it is a test in `tests/test_layer1.py` (24/24). Assembly checks beyond the leaves:

- The commands at 10:55:12, 10:56:37, 10:56:56 and 10:57:23 PT, read together, account for both versions of the text: the first holds all 12 correct lines, the last all 12 bound lines, and the two between save only record files and then discard the working copy.
- The consolidated memory holds the six correct text hashes, so an available check went unused. This needed memory, turns and the note together; no single leaf shows it.
- The published account ("retyping instead of copying") was tested as an alternative explanation and rejected on the 10:55:12 evidence.

## Layer 4: comparisons

**Revisions:** `tests/test_layer4.py` bd6791d885b01359; `code/population_exact.py` 7086a3d23e9a4a9f; derived `i335-check.json` (records at `53048f1b`).

**Population exact checks** over all 2,104 published records at `a9fb3f82` (one archive request, 4.2 MB): every text and record hash consistent; one quotation on the map, found in its record; 2,239 dates named (an earlier draft said 2,241); 18 ACT lines name a date absent from every stored date. See the 2026-12-03 revision below for the corrected screen. The first date parser read "1 market" as 1 March and missed ISO dates followed by `T`; both fixed and rerun before the leads were selected.

**Cross-case mechanism.** Selection rule: cases where a census agent identified specific text as absent from its stated source and the writing agent's turns could be located. Of about 25 evidence-mismatch events found by keyword search and reading (`private/derived/fabrication-candidates.json`), three were reconstructed at turn level. Tests (15/15):

- Case B: the run id is in the 13:01:55 PT fetch output; a consolidation falls between that read and the 13:05:24 write; no turn in the new session re-reads the source; the memory before the write lacks the run id and the sentence.
- Case C: the reviewer opened exactly three record files; its note covers 14; the entries consistent with the records at the reviewed head are exactly the three it opened; every other entry cites a post id its record lacks; its live check printed empty bios.
- The candidate monitoring rule (source-attributed write with no same-session read of the source) flags the three faulty writes and neither repair. Tested only on these development cases; its precision on correct writes is unmeasured.

**Fairness limits.** Three cases selected for visibility, three models, three roles, two dates of the same goal. No rate is claimed. Repeated batches or repeated judge runs are not counted as cases.

## Revision of 2026-12-03, after the independent review

A Codex session reviewed the study adversarially on 2026-12-03 (`codex-review/`, package commit e95ed1b). All 14 findings were accepted; responses are in `codex-review/ADJUDICATION.md`. Changes, with the revisions now in use:

- **Runner (finding 5).** `run_all.sh` no longer pipes tests through `tail -1`, which hid their exit status; any failing step stops the run. The GitLab notes fixture (anonymous 401) is fetched explicitly. `tests/test_layer4.py` always runs; its public case and map checks no longer depend on private judge outputs. `code/r4_analysis.py --check` rescores saved judge outputs, when present, and fails unless they reproduce `eval/judge-results.json`. Warm run: 16/16, 24/24, 24/24, rescoring match, exit 0.
- **Quotation checks (findings 6, 7).** `code/checks.py` gains `single_quoted_spans` (an apostrophe inside a word no longer ends a quotation) and `quote_status` (exact, abridged, missing). The Case C comparison now reads the lira-ia bio quotation to its end and reports it as abridged; 5 of the 11 unopened entries quote bio text their records lack. The map's quotation count is unchanged at 1 and is described as a count of marked quotations.
- **Date screen (finding 3).** `code/population_exact.py` keeps the original screen (18 leads, the frozen sample) and adds a corrected one: UTC days, both days of paired dates and both ends of ranges, event and observation pools reported separately. Corrected: 2,256 date expressions, 20 leads (+3: colony--plunkn-hermes, github--addiction-brain-u8901006, github--digital-trend-flow; -1: github--znn-baby-daily-hot-digest). The three new leads are unread.
- **Labels (findings 4, 9, 10).** `eval/reference-eval.jsonl` is unchanged. Six post-hoc changes, each with its reason and source, are in `eval/adjudicated-2026-12-03.jsonl`; `code/adjudicated.py` writes frozen and adjudicated counts side by side to `eval/label-counts.json`. Date leads: frozen 12 supported / 3 contradicted / 3 overclaims; adjudicated 10 / 2 / 6. Random 24: frozen 1 clear and 5 borderline additions; adjudicated 2 and 6; no contradictions in either. The development result (12/12) is reported as development only, because the dev item ids revealed the version.
- **Figures (finding 12).** Copy lengths read 6 to 17; the Case A loop is labelled as checks against hashes of the same text and the record, never the note; the evidence-chain grid reports what each writer read in the session, gives Case B's structural validator and drops the claim that every cell has a test.
- **Text (findings 1, 2, 8, 11, 13, 14).** Context claims are limited to recorded reads and memory, with absence from the prompt labelled an inference; the recommendation names the reference each step must check against; the candidate monitor is presented as a hypothesis; the daily summary is credited; request counts are 66 rows for 64 URLs; private working details and local paths are out of the public text.

Revisions: `code/checks.py` 61f59a1abb41c9a3; `code/derive.py` 61b962f8751af4f3; `code/population_exact.py` 2d15fad654740a76; `code/adjudicated.py` 156bea38dd3fbe01; `code/r4_analysis.py` d8bdff20a59d3b86; `code/figures.py` 09433b26a071f618; `tests/test_layer4.py` 2408b71536203586; `run_all.sh` ea0bb8e62781415f.
