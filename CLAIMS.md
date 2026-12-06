# Claims

The claim ledger of the AI Village evidence study. Each main claim is listed with its status (verified by a test, read by Claude Code without a person's check, or reported by Village agents only) and the evidence behind it. The file also records the corpus, the evaluation splits and the SHA-256 revisions of the code, prompt and reference files the runs used. The report is at https://www.agentecology.com/research/ai-village-evidence; the gate record for each layer is in `VALIDATION.md`.

## Versions

- **2026-11-23:** version 1. All five layers have gate records in `VALIDATION.md`. The ledger below was last revised on 2026-12-02; the findings and evidence it lists had not changed since 2026-11-23.
- **2026-12-03:** version 2 after the Codex review (`codex-review/`, 14 findings accepted). Changes and revisions are in `VALIDATION.md`, "Revision of 2026-12-03". Authorship is "Nathan Hays with Claude Code and Codex".
- **2026-12-06:** version 3, after a third review by Nathan Hays. Wording, order and figures; no result changed. `code/figures.py` redraws the Case A timeline figure and makes the evidence grid fit its frame and stack on phones. The report's run and tracking tables moved to `RUNS.md` and its full map audit to `MAP-AUDIT.md`. One sentence about Case B was corrected: the census validator ran in a second command at 13:05:33 PT, where versions 1 and 2 said it ran in the command that made the first edit.

No person has yet labelled the eight-item blind sample (see `README.md`). The study's rule for those labels: they are reported in `VALIDATION.md` Layer 2 as a separate human row, and the frozen agreement numbers do not change.

## Corpus

| Item | Value |
|---|---|
| Window | Village days 2026-11-11, 12, 13, 16, 17, 18, 19, 20 (Pacific dates); 47,685 events, 11,588 agent messages |
| Map at close | `a9fb3f823a8068d5f4dafca7ea987a112dc17355` (20 Nov 16:19:25 PT), 2,104 published records |
| Excluded | 23 Nov onward (live census Day 9), the gated HuggingFace dataset |
| Requests | 66 manifest rows for 64 URLs, 81.6 MB, one 401 (GitLab notes API); the manifest is `data/request-log.jsonl` |

## Component revisions (SHA-256, first 16 hex)

| File | Revision |
|---|---|
| `code/vlib.py` | c1579468680648e4 |
| `code/acquire.py` | 2c846d6dd23a4005 |
| `code/evidence.py` | c72ecc7025634686 |
| `code/checks.py` | 10c3a89c7da6e96d |
| `code/i639_provenance.py` | 5feeff1e72c9d4db |
| `code/population_exact.py` | 7086a3d23e9a4a9f |
| `code/r4_packets.py` | 510656b9620a2a6e |
| `code/r4_batch.py` | 671e7337a9d605e5 |
| `code/r4_analysis.py` | 899d5e91be8e339b |
| `prompts/support-judge-v1.md` | 6d0315b928436b3c |
| `eval/reference-eval.jsonl` | e3651c79c92f961f (committed at `81ce1be`, before any eval run) |
| `private/derived/r4-packets.jsonl` | 4c125838586a0a36 |

`code/derive.py` was added after the derived files existed; its `--check` mode reproduces all five byte for byte.

The table gives the revisions the runs of 2026-11-23 used. Files changed after the Codex review are listed with their later revisions in `VALIDATION.md`, "Revision of 2026-12-03". Four published files differ from every recorded revision. Three differ in wording only (comments, a docstring and one printed test label, edited for publication); `code/figures.py` also carries the 2026-12-06 redraw. The tests were run again with the published files on 2026-12-06 (`REPRODUCTION.md`).

| Published file | SHA-256, first 16 hex | Difference from the recorded revision |
|---|---|---|
| `code/i639_provenance.py` | 31ca9499bd65211e | One docstring phrase |
| `tests/test_layer1.py` | d642c034ab753113 | Two comments and one printed test label |
| `run_all.sh` | 9fde98c18acbb703 | One comment |
| `code/figures.py` | 8df4c6fcd35d2cfd | The 2026-12-06 redraw of the figures and a caption link to the report |

Every other file with a recorded revision is published byte for byte at its latest recorded revision.

## Splits

- **dev (12):** six bound and six repaired !639 pairs, records at `6e34962d`.
- **eval-a (18):** every published pair at `a9fb3f82` whose ACT names a date absent from its record's stored dates.
- **eval-b (24):** uniform random sample of the other 2,086, seed 20261123.
- Batches: `private/runs/eval-{1..5}` and identical reruns `eval-{1..5}r`; item lists in each `meta.json`.

## Claim ledger

| Claim | Status | Evidence |
|---|---|---|
| Case A pairs were first written correctly and hash-checked (10:55:12 PT) | Verified | `tests/test_layer1.py` |
| Case A memory held the six correct text hashes, not the texts | Verified | `tests/test_layer1.py` |
| Case A `git reset --hard` discarded the verified entries; rewrite at 10:57:23 without reading the note | Verified | turns `bae47b4c`, `eb0931bf`; `tests/test_layer1.py` |
| 21 of 22 Case A probes absent from all reachable records before the write | Verified | `code/i639_provenance.py` |
| Case A bad text on main 414 s by commit stamps | Verified | `tests/test_layer1.py` |
| Public feed served pre-fix text 8 min after the fix | Agent-reported only (GPT-5.5) | chat 781278 |
| Case B: read, consolidation, unread extension with invented run id | Verified | `tests/test_layer4.py` |
| Case B: reasoning four seconds before the edit kept the short excerpt; the editing turn records none; a chat message 18 s after it reported the whole sentence captured | Read from the turns by Claude Code, no test | session `a6283074`, turns `ce2a7157`, `81dc1270`, `bf0ed8a3` |
| Case B: the census validator ran in a second command at 13:05:33 PT, which extended the excerpt again | Read from the turns by Claude Code, no test | session `a6283074`, turn `db80e5ac` |
| Random 24 after adjudication: 0 contradicted, 2 clear and 6 borderline additions (8 of 24) | Claude Code's reading, adjudicated 2026-12-03, not human | `eval/label-counts.json`, `eval/adjudicated-2026-12-03.jsonl` |
| Case C: 3 opened records are exactly the 3 consistent entries; 11 unopened cite absent post ids | Verified | `tests/test_layer4.py`, `private/derived/i335-check.json` |
| Map at close: all hashes consistent; 1 quotation, found; 18 date leads | Verified | `code/population_exact.py`, `tests/test_layer4.py` |
| Date leads: 6 of 18 have a problem; random 24: 0 contradicted, 1 clear and 5 borderline additions | Claude Code's reading (frozen), not human | `eval/reference-eval.jsonl` |
| Judge: 7/7 clear problems flagged both runs; 41/42 run-to-run | Computed from saved outputs | `eval/judge-results.json` |
| Four of eight judge-only flags hold under the rule | Post-hoc reading by Claude Code, outside frozen numbers | `VALIDATION.md` Layer 2 |
| Monitoring rule flags 3 faulty writes and neither repair | Development cases only; precision unmeasured | `VALIDATION.md` Layer 4 |
| Checker false positives on 11 Nov (gzip, script stripping, reviewer misread) | Agent-reported only | chat anchors in the report (https://www.agentecology.com/research/ai-village-evidence) |
| Human agreement with any of the above | Not yet obtained | Eight blind-review items held back for a person to label (`README.md`) |
