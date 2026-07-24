"""Local, free text embeddings via sentence-transformers.

The model downloads automatically the first time it's used (requires
internet access once) and then runs fully offline and at no cost.
"""

_model = None


def get_model():
    global _model
    if _model is None:
        from sentence_transformers import SentenceTransformer
        _model = SentenceTransformer("all-MiniLM-L6-v2")
    return _model


def embed_texts(texts):
    """Embed a list of strings, returning a list of float vectors."""
    if not texts:
        return []
    model = get_model()
    vectors = model.encode(texts, show_progress_bar=False, convert_to_numpy=True)
    return vectors.tolist()
