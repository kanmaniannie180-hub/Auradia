# Phase 9 — Human Review Summary

## Dataset and review scope

The review contains **50 generated outputs**. The user confirmed that they personally inspected all 50 outputs and marked each one as **No** for the question of whether it contained an unsupported claim.

## Results

| Measure | Result |
|---|---:|
| Outputs reviewed | 50 |
| Marked Yes — unsupported claim | 0 (0%) |
| Marked No — no unsupported claim identified | 50 (100%) |
| Missing values | 0 |
| Source | 50 template |
| Unique seeds | 50 (0–49) |
| Duplicate seeds | 0 |
| Duplicate outputs | 0 |

## Interpretation

For this reviewed sample, the human reviewer did not identify an unsupported claim in any of the 50 outputs.

This result is a description of this sample only. It does **not** establish that all Auradia outputs are free of unsupported claims, and it should not be generalized to unreviewed outputs.

## Limitations

- All 50 records have the `template` source.
- There are no positive (`Yes`) examples in this sample. Therefore, recall/sensitivity for detecting unsupported claims cannot be calculated from these reviews.
- The review labels assess output factuality. They are separate from the nine emotion labels used to train DistilRoBERTa and must not be fed into that emotion-classification evaluation as if they were emotion labels.
- A 100% `No` result is not proof of zero unsupported-claim risk.

## Recommended report wording

> A manual review was conducted on 50 template-sourced generated outputs. The reviewer marked 0 outputs (0%) as containing an unsupported claim and 50 outputs (100%) as containing no identified unsupported claim. These findings apply only to the reviewed sample and should not be interpreted as a guarantee of factuality across all system outputs.

## Provenance

Source file: `review_50(1).csv`  
Review confirmation: The user confirmed personally reviewing all 50 outputs and marking `No` for every row.
