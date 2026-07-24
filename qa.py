"""The retrieval-augmented generation pipeline: retrieve relevant chunks,
then ask Claude to answer strictly from them, with citations.
"""

import os
from .vector_store import query

MODEL = "claude-sonnet-4-6"

NO_DOCS_MESSAGE = "There's nothing in the library yet — upload a document first, then ask away."
NO_KEY_MESSAGE = (
    "ANTHROPIC_API_KEY isn't set, so I can't generate an answer yet. "
    "Add it to your .env file and restart the app."
)


def answer_question(question, top_k=5):
    retrieved = query(question, top_k=top_k)

    if not retrieved:
        return {"answer": NO_DOCS_MESSAGE, "sources": []}

    api_key = os.environ.get("ANTHROPIC_API_KEY")
    if not api_key:
        return {"answer": NO_KEY_MESSAGE, "sources": _format_sources(retrieved)}

    import anthropic

    context_blocks = []
    for i, r in enumerate(retrieved, start=1):
        context_blocks.append(
            f"[{i}] (source: {r['source']}, chunk {r['chunk_index']})\n{r['text']}"
        )
    context = "\n\n".join(context_blocks)

    prompt = f"""You are a careful research assistant. Answer the question using ONLY the
document excerpts below. If the excerpts don't contain the answer, say so plainly
instead of guessing. Whenever you use information from an excerpt, cite it inline
using its bracket number, e.g. [1] or [2][3].

Document excerpts:
{context}

Question: {question}

Answer:"""

    client = anthropic.Anthropic(api_key=api_key)
    try:
        response = client.messages.create(
            model=MODEL,
            max_tokens=1000,
            messages=[{"role": "user", "content": prompt}],
        )
        answer_text = "\n".join(
            block.text for block in response.content if block.type == "text"
        ).strip()
    except Exception as e:
        answer_text = f"Something went wrong calling the model: {e}"

    return {"answer": answer_text, "sources": _format_sources(retrieved)}


def _format_sources(retrieved):
    sources = []
    for i, r in enumerate(retrieved, start=1):
        excerpt = r["text"]
        if len(excerpt) > 320:
            excerpt = excerpt[:320].rsplit(" ", 1)[0] + "…"
        sources.append({
            "label": i,
            "source": r["source"],
            "chunk_index": r["chunk_index"],
            "excerpt": excerpt,
        })
    return sources
