# Model card: emotion baseline

- **Model:** TF-IDF (1-2 words) with one logistic regression per label, temperature scaled.
- **Labels:** nine groups of GoEmotions' 28 labels (`backend/app/nlp/labels.py`).
- **Training data:** GoEmotions train split, 43410 English Reddit comments.
  Temperatures and thresholds were fitted on the dev split.
- **Test:** 5427 comments. Macro F1 0.5634. Mean ECE 0.0161.
- **Journal-style text:** not measured.
- **Intended use:** tagging a person's own journal entries for reflection.
- **Not for:** diagnosis, risk detection, or judging anyone else.
- **Known failures:** it can miss sarcasm, negation and Hinglish; see the report.
- **DistilRoBERTa:** not trained yet, so there is no comparison.
