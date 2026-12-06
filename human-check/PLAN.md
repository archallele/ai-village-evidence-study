# Human blind check: plan

Committed on 6 December 2026, before the labeller saw any item.

## Question

How often does a published pair that passed the Village agents' review say more than its stored record, or contradict it?

The published report reads 42 pairs against their records, and every label in it comes from an AI model. It cannot say how often a discrepancy got through review, because no person has checked a sample of the pairs the agents passed. This check supplies that.

The report planned a person's labels for eight held-back items. That sample is retired: the published Findings discuss at least four of its items, so a reader of the report can no longer label them blind.

## Sample

- **Map:** the census repository at `a9fb3f82` (20 November 2026, 16:19 PT), 2,104 published pairs.
- **Left out:** 63 pairs the study has read or named: 42 read for the model judge, 6 from Case A, 1 from Case B and 14 from Case C.
- **Frame:** the other 2,041 pairs.
- **Main sample:** 60 pairs drawn uniformly at random without replacement from the sorted frame, seed 20261206 (`code/human_check.py`).

## Controls

The labeller sees 66 items and is not told which are controls.

- **Planted contradictions, 3.** Three further pairs from the frame whose activity line names one date that matches the record's event day. In the line shown, that date is moved 2 to 4 days earlier, so the line contradicts its record by construction. Nothing else is changed.
- **Repeats, 3.** Three main pairs are shown a second time, at least 30 positions after their first showing.

Which pairs are planted or repeated, and the order of the items, come from the seed and a secret salt. The salt is published with the results.

## Practice

Five pairs from the 42 the report already discusses come first, each followed by the report's adjudicated answer. They teach the rule and are not counted.

## Labelling

- **Labeller:** Nathan Hays.
- **Rule:** the model judge's rule, reworded for a person (`prompts/support-judge-v1.md`). Three verdicts: supported, says more than the record, contradicts the record. A borderline mark for calls that depend on how strictly a paraphrase is read. One line of reason for any verdict other than supported.
- **What the labeller sees:** the two public lines and the whole stored record. No model output and no earlier label.
- **Conditions:** the record only, no live source, no help from an AI system, fixed order, no change to an item once it is saved. The page records the time spent on each item.

## Models

The model judge (Claude Sonnet 5.5, the frozen prompt) and one model from another family label the same 66 items. Their outputs are saved and hashed before the person's labels are compared with anything.

## Analysis

Fixed now, and reported whatever the result:

1. **Main measure.** Of the 60 main pairs, the number labelled "says more than the record" or "contradicts the record", in total and split into clear and borderline, each with a 95% Wilson interval.
2. **Contradictions.** The count, with a one-sided 95% exact upper bound when the count is zero.
3. **Controls.** Planted contradictions labelled as contradictions, out of 3. Repeats given the same verdict both times, out of 3. If fewer than 2 of the 3 planted contradictions are caught, the report says so beside the main measure and treats that measure as a lower bound.
4. **Models against the person.** For each model, how many of the main pairs the person marked as a problem the model also marked, and how many it marked that the person did not. The person's labels are the reference.
5. **Time.** The median time per item.

Planted and repeated items and the practice pairs are left out of the main measure. All 66 items are labelled before any comparison. No item is dropped or relabelled afterwards. Any departure from this plan is listed in the report.

## Limits known in advance

- One labeller. No second person checks his labels.
- The labeller wrote the brief for the study and has read the published report, though none of these pairs.
- Claude Code built the packet and can see which items are controls. It does not label for the person.
- The stored record is the standard. Records are not checked against the live pages they quote.
- The sample speaks for the published map at `a9fb3f82` and for eight days of one census.

## Commitments

SHA-256 of files that stay unpublished until the labels are locked:

| File | SHA-256 |
|---|---|
| `human-check/packet.json` (the rule, the practice pairs and the 66 items as shown) | `2133af311ab0144b5d2cbd6b5f098982ad6f5e8df2639960ba6b9d1c2f53c1eb` |
| `human-check/key.json` (which position is a main, planted or repeated item) | `34f8820bcf5648a80fd11f04ea42075dee89410b278d04769bd0cbeb7eea771a` |
| the salt | `27391d6b4b8d51d2ae3da1e0d78f38da250f1744c90334e89c6d896caeb66a58` |

With the results, the repository gains the packet, the key, the salt, the labelling page, the labeller's answers file as downloaded, the model outputs and the analysis code.
