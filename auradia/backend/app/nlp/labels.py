"""GoEmotions' 28 labels grouped into the nine used by Auradia."""

# Index order matches GoEmotions' emotions.txt.
GOEMOTIONS = (
    "admiration amusement anger annoyance approval caring confusion curiosity desire "
    "disappointment disapproval disgust embarrassment excitement fear gratitude grief joy "
    "love nervousness optimism pride realization relief remorse sadness surprise neutral"
).split()

GROUPS = {
    "joy": ["joy", "amusement", "excitement", "relief"],
    "affection": ["admiration", "caring", "love", "gratitude"],
    "optimism_pride": ["optimism", "pride", "approval", "desire"],
    "sadness": ["sadness", "grief", "disappointment", "remorse", "embarrassment"],
    "anger": ["anger", "annoyance", "disapproval", "disgust"],
    "anxiety": ["fear", "nervousness"],
    "curiosity_surprise": ["curiosity", "surprise", "realization"],
    "confusion": ["confusion"],
    "neutral": ["neutral"],
}
LABELS = list(GROUPS)


def group(indices: list[int]) -> list[int]:
    names = {GOEMOTIONS[i] for i in indices}
    return [int(bool(names & set(GROUPS[label]))) for label in LABELS]
