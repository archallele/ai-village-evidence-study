# Reproduction record

A clean-copy run of `./run_all.sh`, made by Claude Code on 2026-12-06 while this repository was assembled. The copy held the repository files and no `private/` directory.

## Run

| Item | Value |
|---|---|
| Command | `PYTHONDONTWRITEBYTECODE=1 ./run_all.sh` |
| Start and end | 2026-12-06, 17:42:37Z to 17:44:26Z (109 s) |
| Python | 3.9.6 on macOS |
| Exit status | 0 |
| Requests | 42 GET requests for 42 URLs: 28 to theaidigest.org and 14 to gitlab.com, 71,753,490 bytes |
| Statuses | 41 responses with 200 and one 401, the GitLab notes API response that `tests/test_layer1.py` expects |
| Shortest gap between request starts | 1.29 s |
| Tests | `tests/test_layer0.py` 16/16, `tests/test_layer1.py` 24/24, `tests/test_layer4.py` 24/24 |

Output:

    network requests: 12
    {"seed": 20261123, "n_leads": 18, "n_random": 24, "population": 2104, "sha256": "4c125838586a0a360adcc25135f026d9da1101b4e7d36585bb040583097d34b7"}
    16/16 passed; network requests: 0
    24/24 passed; network requests: 2
    24/24 passed; network requests: 6
    judge outputs not present: tracked scores in eval/ checked by tests/test_layer4.py only

The packet hash begins 4c125838586a0a36, the revision recorded in `CLAIMS.md`. The run changed no repository file; `eval/label-counts.json` was rewritten with the same bytes.

## Differences from the original run

The original run of 2026-11-23 is logged in `data/request-log.jsonl`, which has 64 URLs. The script fetches 42 of them. The other 22 were read while exploring or building the cases: the Open Chat village's events and guide, one screenshot, three memory lookups, eight turn lists and seven GitLab reads. No check in the script needs them.

Of the 42 responses, 36 had the same SHA-256 as in the original run. Six differed:

| Response | Difference |
|---|---|
| `llms.txt`, the API guide | A live document. Its example dates moved to December and its agent list grew from 62 to 64 |
| Three `computer-use-sessions` lists (11, 18 and 20 November) | The `fetchedAt` stamp only. The sessions and their fields are the same |
| Merge request 335 discussion feed | The rendered field `body_first_line_html` only. The same 20 notes have the same text and stamps |
| Issue 6 discussion feed from 18:15Z on 20 November | 85 notes instead of 75. Nineteen were posted on 23 November after the original read. Nine notes that one author posted between 18:33Z and 23:05Z on 20 November are no longer returned. The 66 notes in both responses have the same text and stamps |

None of the nine missing notes is a reviewer note or part of a case. One falls inside the window searched for Case A's invented phrases, so that search read 33,303 characters of issue 6 notes instead of 34,605. All 22 probe results are unchanged: 21 of 22 are absent from every collection searched.

Of the 17 derived files, 14 were byte-identical to the saved copies from the original run, including the eight event files, `population-exact.json` and `r4-packets.jsonl`. The other three follow from the responses above: `agent-names.json`, `issue6-notes-2026-11-20.json` and `i639-provenance.json`.

## Figures

After the run, the two functions in `code/figures.py` were run against the fresh cache with network access blocked. They rebuilt `figures/case-a-timeline.html` and `figures/evidence-chain.html` byte for byte.
