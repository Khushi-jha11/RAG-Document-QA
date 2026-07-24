# The Reading Room — RAG Document Q&A

Upload documents (PDF, DOCX, TXT, or Markdown) and ask questions about them in
plain language. The app retrieves the most relevant passages using vector
similarity search, then asks Claude to answer strictly from those passages —
with inline citations back to the source file and chunk.

This is a real Retrieval-Augmented Generation (RAG) pipeline: chunking,
embeddings, a vector database, and grounded generation — not just a wrapper
around an API call.

## How it works

1. **Upload** — a document is parsed into raw text, split into overlapping
   chunks, embedded locally with `sentence-transformers`, and stored in a
   persistent **ChromaDB** vector database.
2. **Ask** — your question is embedded the same way, and the most similar
   chunks are retrieved by vector similarity.
3. **Answer** — those chunks are passed to Claude along with your question,
   with instructions to answer only from what's provided and to cite its
   sources. The app then displays those source excerpts alongside the answer
   so you can verify it yourself.

Embeddings run locally and are free — the only paid API call is the final
answer generation through Claude.

## Project structure

```
rag-document-qa/
├── app.py                     # Flask app & API routes
├── requirements.txt
├── .env.example
├── rag/
│   ├── parser.py               # PDF/DOCX/TXT/MD text extraction
│   ├── chunker.py               # Overlapping chunk splitting
│   ├── embeddings.py            # sentence-transformers embedding wrapper
│   ├── vector_store.py          # ChromaDB persistence & similarity search
│   └── qa.py                    # Retrieval + Claude-based answer generation
├── templates/
│   └── index.html
├── static/
│   ├── style.css
│   └── script.js
├── chroma_db/                  # Persistent vector database (created at runtime)
└── uploads/                    # Temporary file storage (cleared after processing)
```

## Getting started

### 1. Clone & install

```bash
git clone <your-repo-url>
cd rag-document-qa
python3 -m venv venv
source venv/bin/activate        # Windows: venv\Scripts\activate
pip install -r requirements.txt
```

> The first run downloads the embedding model (`all-MiniLM-L6-v2`, ~90MB)
> automatically. This requires an internet connection once; after that,
> embeddings run fully offline.

### 2. Add your API key

```bash
cp .env.example .env
# then edit .env:
# ANTHROPIC_API_KEY=sk-ant-...
```

Get a key at [console.anthropic.com](https://console.anthropic.com/). Without
it, documents can still be uploaded and indexed, but answer generation won't
work.

### 3. Run it

```bash
python app.py
```

Open `http://localhost:5000` in your browser, upload a document, and start
asking questions.

## Design notes / things worth knowing

- **Chunking:** documents are split into ~220-word chunks with a 40-word
  overlap (`rag/chunker.py`) so context isn't lost at chunk boundaries. Tune
  this for your use case — smaller chunks are more precise, larger chunks
  keep more context per retrieval.
- **Persistence:** the vector database lives in `chroma_db/` and persists
  across restarts. Use the "Clear the library" button (or `POST /api/clear`)
  to wipe it.
- **Multiple documents:** you can upload several documents; retrieval will
  pull the most relevant chunks across all of them, and each source excerpt
  shows which file it came from.
- **No user accounts / sessions:** this is a single shared library by design,
  meant for personal or small-team use. Add auth if you deploy it publicly.

## Extending it

- **Swap the embedding model:** edit `rag/embeddings.py`. Any
  `sentence-transformers`-compatible model works.
- **Change the LLM:** edit `MODEL` in `rag/qa.py`.
- **Tune retrieval:** adjust `top_k` in `answer_question()` (`rag/qa.py`) to
  retrieve more or fewer chunks per question.
- **Swap the vector store:** `rag/vector_store.py` is a thin wrapper — swap
  ChromaDB for Pinecone, Weaviate, or FAISS without touching the rest of the
  app.

## API

| Route            | Method | Description                                   |
|-------------------|--------|------------------------------------------------|
| `/api/upload`      | POST   | Upload a document (`document` form field)       |
| `/api/ask`         | POST   | `{ "question": "..." }` → grounded, cited answer |
| `/api/documents`   | GET    | List indexed documents and chunk counts         |
| `/api/clear`       | POST   | Wipe the vector database                        |

## License

MIT — see LICENSE.
