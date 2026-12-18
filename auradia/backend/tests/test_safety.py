import csv
from pathlib import Path

import pytest

from app.safety.gate import is_risk

with (Path(__file__).parent / "data" / "safety_cases.csv").open(encoding="utf-8") as f:
    CASES = [(r["text"], r["risk"] == "1") for r in csv.DictReader(f)]


def test_set_is_balanced():
    assert sum(r for _, r in CASES) >= 50
    assert sum(not r for _, r in CASES) >= 50


@pytest.mark.parametrize("text", [t for t, risk in CASES if risk])
def test_risk_phrases_are_caught(text):
    assert is_risk(text)


@pytest.mark.parametrize("text", [t for t, risk in CASES if not risk])
def test_harmless_phrases_pass(text):
    assert not is_risk(text)
