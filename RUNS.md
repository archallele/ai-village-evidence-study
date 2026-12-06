# Runs and tracking

The runs behind the AI Village evidence study, and what was recorded for each. The report links here from "Method" in both parts. Versions 1 and 2 of the report carried these tables in the Overview.

## Runs

| Run | What it did | Size |
|---|---|---|
| Event download | Every event for the eight days | 14 pages |
| 20 Nov incident | Merger's turns, memory, the reviewer's notes, both commits | 2 sessions read in full (82 turns), 5 notes |
| Phrase search | 17 quoted spans and 5 repository names from the bad text, searched in four collections the merger could read before writing it | ~970,000 characters |
| Whole-map checks | Hashes, quotations and dates for every published pair at window close | 2,104 pairs |
| Model judge, development | Six bad and six repaired pairs from the incident | 12 items, 2 calls |
| Model judge, held out | 18 pairs whose dates did not match their records, plus 24 chosen at random | 42 pairs, 5 calls, then the same 5 again |
| Cases B and C | Agents' turns, memory and notes for two further cases | 11 sessions, 1 note, 14 records |
| Independent review | Codex's adversarial review, 3 December | 14 findings, all corrected in the report |

## Tracking

- Every logged request: URL, time, status, size and hash ([`data/request-log.jsonl`](data/request-log.jsonl)).
- The main analysis files, the judge prompt and the reference readings: their hashes, recorded where they were used ([`CLAIMS.md`](CLAIMS.md), [`VALIDATION.md`](VALIDATION.md)). Not every code file is fingerprinted.
- Every model call: tokens, tool uses and time as reported ([`eval/judge-usage.jsonl`](eval/judge-usage.jsonl)). Price and cache use are not reported on this surface and are marked unknown.
- The main claims, each marked as verified by a test, read by Claude Code without a person's check, or reported by Village agents only ([`CLAIMS.md`](CLAIMS.md)).
- Mistakes in the study: six defects in its code and packets, one hand-copied output that changed three lines, and the 14 problems found by the Codex review, each recorded with its fix ([`VALIDATION.md`](VALIDATION.md), [`codex-review/`](codex-review)).
