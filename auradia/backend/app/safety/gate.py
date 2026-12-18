"""Rule-based risk check. Runs before any model or LLM call."""

import re
import unicodedata
from functools import lru_cache
from pathlib import Path

RULES = Path(__file__).with_name("rules.txt")

RESOURCES = [
    {"name": "Tele-MANAS (free, 24x7)", "phone": ["14416", "1-800-891-4416"]},
    {"name": "Emergency", "phone": ["112"]},
]


@lru_cache
def _patterns() -> list[re.Pattern[str]]:
    lines = RULES.read_text(encoding="utf-8").splitlines()
    return [re.compile(x) for x in lines if x.strip() and not x.startswith("#")]


def normalise(text: str) -> str:
    text = unicodedata.normalize("NFKC", text).lower().replace("’", "'")
    return re.sub(r"\s+", " ", text)


def is_risk(text: str) -> bool:
    cleaned = normalise(text)
    return any(p.search(cleaned) for p in _patterns())
