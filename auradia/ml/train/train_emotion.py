"""Fine-tune DistilRoBERTa on the nine labels. Run on a free Colab or Kaggle GPU.

pip install torch transformers scikit-learn joblib
python ml/train/train_emotion.py

Temperature and thresholds are fitted on the dev split only.
"""

import csv
import json

import numpy as np
import torch
from sklearn.metrics import f1_score
from torch.utils.data import DataLoader
from transformers import AutoModelForSequenceClassification, AutoTokenizer
from train_baseline import LABELS, ROOT, ece, load

NAME, EPOCHS, BATCH = "distilroberta-base", 3, 32
device = "cuda" if torch.cuda.is_available() else "cpu"


def main() -> None:
    torch.manual_seed(7)
    tokenizer = AutoTokenizer.from_pretrained(NAME)
    model = AutoModelForSequenceClassification.from_pretrained(
        NAME, num_labels=len(LABELS), problem_type="multi_label_classification"
    ).to(device)

    def batches(texts, y, shuffle=False):
        def collate(rows):
            enc = tokenizer([r[0] for r in rows], truncation=True, max_length=128,
                            padding=True, return_tensors="pt")
            enc["labels"] = torch.tensor(np.array([r[1] for r in rows]), dtype=torch.float)
            return enc

        return DataLoader(list(zip(texts, y)), BATCH, shuffle=shuffle, collate_fn=collate)

    train, dev, test = (load(s) for s in ("train", "dev", "test"))
    optimiser = torch.optim.AdamW(model.parameters(), lr=2e-5)
    for epoch in range(EPOCHS):
        model.train()
        for batch in batches(*train, shuffle=True):
            loss = model(**batch.to(device)).loss
            loss.backward()
            torch.nn.utils.clip_grad_norm_(model.parameters(), 1.0)
            optimiser.step()
            optimiser.zero_grad()
        print(f"epoch {epoch + 1} done, last loss {loss.item():.4f}")

    model.eval()

    @torch.no_grad()
    def logits(data):
        return torch.cat([model(**b.to(device)).logits.cpu() for b in batches(*data)])

    dev_logits, dev_y = logits(dev), torch.tensor(dev[1], dtype=torch.float)
    log_t = torch.zeros(len(LABELS), requires_grad=True)  # one temperature per label
    fit = torch.optim.LBFGS([log_t], lr=0.1, max_iter=100)
    bce = torch.nn.BCEWithLogitsLoss()

    def closure():
        fit.zero_grad()
        loss = bce(dev_logits / log_t.exp(), dev_y)
        loss.backward()
        return loss

    fit.step(closure)
    temperature = log_t.exp().detach()
    p_dev = torch.sigmoid(dev_logits / temperature).numpy()
    grid = np.arange(0.05, 0.9, 0.01)
    thresholds = np.array([
        max(grid, key=lambda t: f1_score(dev[1][:, i], p_dev[:, i] >= t, zero_division=0))
        for i in range(len(LABELS))
    ])

    test_logits, y = logits(test), test[1]
    before = torch.sigmoid(test_logits).numpy()
    after = torch.sigmoid(test_logits / temperature).numpy()
    per_label = f1_score(y, after >= thresholds, average=None, zero_division=0)
    report = {
        "model": NAME,
        "epochs": EPOCHS,
        "macro_f1": float(per_label.mean()),
        "per_label_f1": dict(zip(LABELS, per_label.tolist())),
        "mean_ece_before": float(np.mean([ece(y[:, i], before[:, i]) for i in range(len(LABELS))])),
        "mean_ece_after": float(np.mean([ece(y[:, i], after[:, i]) for i in range(len(LABELS))])),
    }
    journal = ROOT / "ml" / "data" / "journal_test.csv"
    if journal.exists():  # hand-labelled entries, never used for fitting
        with journal.open(encoding="utf-8") as f:
            rows = list(csv.DictReader(f))
        truth = np.array([[int(n in r["labels"].split()) for n in LABELS] for r in rows])
        z = logits(([r["text"] for r in rows], truth))
        found = torch.sigmoid(z / temperature).numpy() >= thresholds
        report["journal_macro_f1"] = float(f1_score(truth, found, average="macro",
                                                    zero_division=0))
        report["journal_n"] = len(rows)
    (ROOT / "ml" / "reports").mkdir(parents=True, exist_ok=True)
    (ROOT / "ml" / "reports" / "distilroberta.json").write_text(json.dumps(report, indent=2))
    out = ROOT / "ml" / "models" / "distilroberta"
    model.save_pretrained(out)
    tokenizer.save_pretrained(out)
    (out / "calibration.json").write_text(json.dumps(
        {"temperature": temperature.tolist(), "thresholds": thresholds.tolist()}))
    print(json.dumps(report, indent=2))


if __name__ == "__main__":
    main()
