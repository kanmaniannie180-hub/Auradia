"""Topics from entry text by keyword. Simple on purpose: it misses paraphrases."""

import re

KEYWORDS = {
    "work": r"work|office|boss|manager|colleague|shift|meeting|internship",
    "study": r"stud(y|ied|ying)|exam|class|lecture|assignment|college|revision|padhai",
    "sleep": r"sleep|slept|insomnia|nap|woke|neend",
    "family": r"family|mum|mom|dad|mother|father|sister|brother|parents|ghar wale",
    "friends": r"friends?|dost|hang(ing)? out",
    "health": r"doctor|sick|ill|headache|fever|health",
    "money": r"money|rent|salary|fees|bills?|loan|paisa|paise",
    "exercise": r"run|ran|gym|workout|walk(ed)?|yoga|exercise|cycling",
    "hobbies": r"paint(ed|ing)?|music|guitar|reading|novel|game|gardening|cooking|dance",
}
_PATTERNS = {k: re.compile(rf"\b({v})\b", re.IGNORECASE) for k, v in KEYWORDS.items()}


def detect(text: str) -> list[str]:
    return [topic for topic, pattern in _PATTERNS.items() if pattern.search(text)]
