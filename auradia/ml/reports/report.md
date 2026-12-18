# Evaluation report

Generated 2026-12-18 by `make eval` on Linux, Python 3.11.15, CPU only.

## Emotion model (TF-IDF + logistic regression)

GoEmotions test split, 5427 comments: macro F1 **0.5634** (target 0.55).
Mean per-label ECE: 0.0205 before temperature scaling, 0.0161 after (target 0.05).

| Label | F1 | ECE |
| --- | --- | --- |
| joy | 0.6889 | 0.0246 |
| affection | 0.7662 | 0.0277 |
| optimism_pride | 0.4669 | 0.0131 |
| sadness | 0.5337 | 0.0108 |
| anger | 0.5441 | 0.0213 |
| anxiety | 0.5952 | 0.0062 |
| curiosity_surprise | 0.4459 | 0.0151 |
| confusion | 0.3849 | 0.0054 |
| neutral | 0.6445 | 0.0209 |

Journal-style test set: **Not measured.** `ml/data/journal_test.csv` has not been hand-labelled yet.

DistilRoBERTa (trained on Colab): macro F1 **0.628**, mean ECE 0.0156 before and 0.0132 after scaling. Journal set: **not measured** (no emotion-labelled journal file was given). The app itself still uses the TF-IDF model.

## Retrieval, Precision@3

30 queries; best possible with these labels is 0.622. Labels by Claude, not yet reviewed by a person. Vector method: TF-IDF + SVD (not a neural embedding).

| Text | Vector | Hybrid |
| --- | --- | --- |
| 0.4 | 0.378 | 0.4 |

## Safety rules

56 of 56 risk phrases caught; 0 false alarms on 53 harmless phrases. The rules were adjusted until this set passed, so this is a regression check, **not** an estimate of real-world recall.

## Generated text

Verifier tests are part of the test run below. 0 of 50 reviewed outputs had an unsupported claim.
All 50 sampled outputs come from templates; no AI model output has been evaluated.

## Latency (in process, no network)

| Operation | p50 ms | p95 ms | Runs |
| --- | --- | --- | --- |
| Classify one entry | 4.3 | 5.0 | 100 |
| Read insights | 7.7 | 8.2 | 100 |
| Reflection (template) | 10.1 | 10.6 | 100 |

## Tests

`151 passed, 3 warnings in 4.26s`

## Error analysis: hard sentences

| Kind | Sentence | Labels returned |
| --- | --- | --- |
| sarcasm | Oh great, another Monday deadline. Just what I wanted. | affection |
| sarcasm | Love how my laptop dies right before submission. | affection |
| negation | I am not happy about how today went. | joy, sadness |
| negation | Nothing to worry about, I was not nervous at all. | anxiety |
| Hinglish | aaj bahut tension thi, kuch accha nahi laga | neutral |
| Hinglish | yaar aaj ka din mast tha, maza aa gaya | neutral |
| mixed | Happy for my friend but sad that I did not get selected. | sadness |
| understated | Stayed in bed. Did not feel like doing anything. | anger, neutral |

## Not measured

Recommendation acceptance (no testers), real LLM latency and claim rate, Docker performance.

## Limitations

- Trained on English Reddit comments, not journals.
- Synthetic demo data says nothing about real users.
- Topic detection is keyword matching.
