"""Persistent vector storage & similarity search, backed by ChromaDB."""

import os
from .embeddings import embed_texts

CHROMA_DIR = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "chroma_db")
COLLECTION_NAME = "documents"

_client = None
_collection = None


def _get_client():
    global _client
    if _client is None:
        import chromadb
        os.makedirs(CHROMA_DIR, exist_ok=True)
        _client = chromadb.PersistentClient(path=CHROMA_DIR)
    return _client


def get_collection():
    global _collection
    if _collection is None:
        client = _get_client()
        _collection = client.get_or_create_collection(name=COLLECTION_NAME)
    return _collection


def add_chunks(chunks, source, doc_id):
    """Embed and store a list of text chunks belonging to one document."""
    if not chunks:
        return
    collection = get_collection()
    embeddings = embed_texts(chunks)
    ids = [f"{doc_id}::{i}" for i in range(len(chunks))]
    metadatas = [{"source": source, "chunk_index": i, "doc_id": doc_id} for i in range(len(chunks))]
    collection.add(documents=chunks, embeddings=embeddings, ids=ids, metadatas=metadatas)


def query(question, top_k=5):
    """Return the top_k most relevant chunks for a question."""
    collection = get_collection()
    if collection.count() == 0:
        return []

    top_k = min(top_k, collection.count())
    q_embedding = embed_texts([question])[0]
    results = collection.query(query_embeddings=[q_embedding], n_results=top_k)

    hits = []
    docs = results.get("documents", [[]])[0]
    metas = results.get("metadatas", [[]])[0]
    dists = results.get("distances", [[]])[0]
    for text, meta, dist in zip(docs, metas, dists):
        hits.append({
            "text": text,
            "source": meta.get("source", "unknown"),
            "chunk_index": meta.get("chunk_index", 0),
            "distance": dist,
        })
    return hits


def list_documents():
    """Return a summary of documents currently stored, with chunk counts."""
    collection = get_collection()
    if collection.count() == 0:
        return []
    data = collection.get(include=["metadatas"])
    counts = {}
    for meta in data["metadatas"]:
        src = meta.get("source", "unknown")
        counts[src] = counts.get(src, 0) + 1
    return [{"name": name, "chunks": count} for name, count in counts.items()]


def clear():
    """Delete all stored documents and start fresh."""
    global _collection
    client = _get_client()
    try:
        client.delete_collection(COLLECTION_NAME)
    except Exception:
        pass
    _collection = client.get_or_create_collection(name=COLLECTION_NAME)
