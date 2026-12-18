# Labelling the journal test set

1. Do this yourself, without running the model on these sentences.
2. In `journal_to_label.csv`, fill `labels` with one or more of these, separated by spaces:
   `joy affection optimism_pride sadness anger anxiety curiosity_surprise confusion neutral`
3. Edit or replace sentences that do not sound like a journal you would write. They are synthetic,
   written by Claude, and the last 50 join two of the first 50.
4. Save as `journal_test.csv`, then run `make eval`.
