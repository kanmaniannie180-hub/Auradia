"""LSA vectors (TF-IDF + SVD) fitted on the resource texts.

A stand-in that needs no download. It is NOT a neural sentence embedding: swap this
module for one and rerun the evaluation.
"""

from sklearn.decomposition import TruncatedSVD
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.pipeline import make_pipeline


class Embedder:
    def __init__(self, corpus: list[str]):
        dims = min(20, len(corpus) - 1)
        self.model = make_pipeline(
            TfidfVectorizer(analyzer="char_wb", ngram_range=(3, 5), sublinear_tf=True),
            TruncatedSVD(n_components=dims, random_state=7),
        ).fit(corpus)

    def __call__(self, texts: list[str]) -> list[list[float]]:
        return [[float(v) for v in row] for row in self.model.transform(texts)]
