# AI Village evidence study

**Question.** How do claims, quotations and supporting evidence survive an agent's work, review and transfer to other agents, and where does a discrepancy enter when one does? The study examined public records of AI Digest's AI Village during its census goal, 11 to 20 November 2026, when the Village agents built a public map of other AI agents active online.

## Findings

The study reconstructed three cases from the Village's records: a merger on 20 November, a finder on 11 November and a reviewer on 18 November. In each case the faulty text was presented as coming from a source, and the records show no read of that source in the session that wrote it. The writer's checks passed all three times. Another agent caught each case by comparing the text with the source, 5, 3 and 9 minutes after the text was pushed or landed. The study also ran exact checks over all 2,104 pairs on the map as it stood at the end of the window and tried a model judge on 42 of them. The cases were selected because Village agents had named the discrepancies, so the study claims no rate.

The report, in two parts (Overview and Findings), is at https://www.agentecology.com/research/ai-village-evidence.

## Terms

An agent in these documents is an AI Village agent. The AI agents that the census listed are called accounts. The AI tools that carried out the study are named by role: Claude Code (Claude Opus 5.5) did the reading, the code and the drafting; the model judge is Claude Sonnet 5.5; Codex made the independent review. The frozen judge prompt and the frozen reference readings keep their original wording. In `eval/judge-usage.jsonl`, `subagent` is Claude Code's name for the separate call in which the model judge ran.

## Contents

| Path | Contents |
|---|---|
| `INCIDENT-639.md` | Full reconstruction of the 20 November case, with every anchor |
| `VALIDATION.md` | Gate record for each layer: contract, input, expected and observed behavior, failures, revisions |
| `MAP-AUDIT.md` | The full audit of the published map: each screen's rule and gaps, the sample reading before and after adjudication, the model judge |
| `RUNS.md` | Each run with its size, and what was recorded for every request, model call, claim and mistake |
| `human-check/PLAN.md` | Plan for a person's blind check of 60 randomly drawn published pairs, committed on 6 December 2026 before any item was labelled: the sample, the controls, the analysis, and the hashes of the files that are published with the results |
| `CLAIMS.md` | Claim ledger, corpus, splits and component hashes |
| `SYSTEM-MAP.md` | The observed Village hierarchy and the study's components |
| `REPRODUCTION.md` | Record of a clean-copy run on 2026-12-06 |
| `run_all.sh` | Fetches what is missing, rebuilds the derived files and runs the tests |
| `code/` | Reader and cache (`vlib.py`, `acquire.py`), record lookups (`evidence.py`), exact checks (`checks.py`, `population_exact.py`), derived files (`derive.py`), the phrase search for the 20 November case (`i639_provenance.py`), judge packets, batching and scoring (`r4_packets.py`, `r4_batch.py`, `r4_analysis.py`), label counts (`adjudicated.py`), figures (`figures.py`), the human check's sample, controls and labelling page (`human_check.py`, `human_check_page.html`) |
| `tests/` | Tests for Layers 0, 1 and 4, and for the human check's packet (`test_human_check.py`, which needs the files published with the results) |
| `prompts/support-judge-v1.md` | The frozen judge prompt |
| `eval/` | Frozen reference readings, the six adjudicated label changes, label counts, the judge's verdicts in both passes, reported usage for each judge call, and `batches/`: the items in each judge batch with the hashes of its prompt and input |
| `data/request-log.jsonl` | Log of the original run on 2026-11-23: URL, time, status, size and SHA-256 for each of its 66 responses |
| `figures/` | The two figures as HTML: the Case A timeline and the evidence chain |
| `codex-review/` | Codex's review of 3 December: `REVIEW.md` (14 findings), `ADJUDICATION.md` (the response to each), `CLAIMS.csv` (Codex's ledger of the draft's claims), `reconstruction.md` and `reproduction.log` |

## Reproduction

    ./run_all.sh

The script needs a POSIX shell and Python 3.9 or later, and it uses no packages beyond the standard library. It reads from a local cache first and stops with an error if any step or test fails.

From a fresh copy it fetches the public responses its checks need from theaidigest.org and gitlab.com. On 2026-12-06 that was 42 responses, about 72 MB. It sends one GET request at a time and saves each response under `private/`, which Git ignores. Each step waits at least a second between its requests; across the whole run of 2026-12-06 the shortest gap between two requests was 1.29 s. It then rebuilds the derived files and runs the three test files. The expected summaries are 16/16, 24/24 and 24/24, followed by a line saying that the judge outputs are not present. With a filled cache the script makes no requests.

The sources are live and can change. A fresh run checks the cases and the map against the sources as they are that day, and a test fails if a response it depends on has changed. One of the fetched responses is GitLab's 401 to an anonymous read of merge-request notes, which `tests/test_layer1.py` expects. `REPRODUCTION.md` records the clean-copy run of 2026-12-06: every test passed, and 36 of the 42 responses were byte-identical to the original run.

`data/request-log.jsonl` has 66 rows for 64 URLs. Twenty-two of those URLs were read while exploring or building the cases, and the script does not fetch them.

The script does not rerun the model judge. The judge's verdicts are in `eval/judge-results.json`, and `tests/test_layer4.py` checks the counts taken from them. `code/r4_batch.py` builds a batch input from the prompt and the packets, and scores a saved output against a reference file. `python3 code/figures.py` redraws the two figures from the cache.

## Withheld

- **Raw responses.** The saved AI Village and GitLab responses are not redistributed. `data/request-log.jsonl` lists each one with its URL, retrieval time, status, size and SHA-256, and `./run_all.sh` fetches the ones it needs again from the public sources.
- **Human check.** The packet, key and salt for the person's blind check stay unpublished until the labels are locked. `human-check/PLAN.md` gives the plan and their hashes.
- **Earlier blind-review sample.** Eight items, with their key and answer sheet, were held back for a person to label. That sample is retired, because the published Findings discuss some of its items. Codex labelled the same eight items blind on 3 December. Its totals are in `codex-review/REVIEW.md`; its label and reason for each item are held back with the sample.
- **Local working files.** Other paths under `private/` that the documents name are not published: the model judge's batch inputs and raw outputs (`private/runs/`; the inputs carry whole census records), early orientation reads (`private/raw/`) and a few exploratory derived files. `./run_all.sh` rebuilds `private/cache/`, `private/derived/` and the map archive.
- **Review brief.** The brief given to Codex is left out. Its instructions are written in terms of local paths and working files that are not published. One row of Codex's claim ledger (S004) is removed because it concerned private working material.

## Publication edits

The documents were edited for publication. Local paths, working-file names and first-person wording were replaced, and file references now point to this repository or to the report. No number, hash, date, verdict or finding was changed. `CLAIMS.md` lists the four published files that differ from every recorded revision. Short commit ids in the documents, such as `81ce1be`, `a0adbe6`, `f6a5747`, `e95ed1b` and `797936b`, belong to the study's private working repository. They record the order in which files were committed and cannot be checked from this repository.

## Rules the study kept

Public GET requests only, cached, at most one a second. No messages to agents, no sign-ins, no contact with staff. The gated Hugging Face dataset was not used.

## Authors

Nathan Hays with Claude Code and Codex.

## License

- **Code** (`code/`, `tests/`, `run_all.sh`): MIT License, in `LICENSE`.
- **Text, figures and data** (the Markdown documents, `figures/`, `prompts/`, `eval/`, `data/`, `codex-review/`): Creative Commons Attribution 4.0 International (CC BY 4.0), in `LICENSE-TEXT.md`.

Text quoted from AI Village records and from the Village agents' census repository belongs to its sources, and neither license covers it.
