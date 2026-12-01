# Enterprise Document Search

Semantic search over your own PDF documents. Upload a PDF, ask a question in plain language, and get back the most relevant passages with the page they came from and a similarity score.

The backend also contains the generation half of a RAG pipeline (an LLM answer service and a cross-encoder reranker). They are implemented but **not yet connected to the query endpoint**, so today the app returns retrieved passages rather than generated answers. See [Current status](#current-status).

**Live demo:** https://enterprise-docsearch-abdullah.vercel.app

## How it works

```mermaid
flowchart LR
    A[PDF upload] --> B[Text extraction<br/>pypdf]
    B --> C[Cleaning and chunking<br/>500 chars, 50 overlap]
    C --> D[Embeddings<br/>FastEmbed bge-small-en-v1.5]
    D --> E[(Pinecone index)]
    Q[Question] --> F[Query embedding]
    F --> E
    E --> G[Top 5 passages<br/>text, page, score]
    G -. not wired yet .-> H[Reranker and LLM answer]
```

**Ingestion** (`POST /api/upload`)

1. The PDF is read page by page with `pypdf`. Hyphenated line breaks are joined and whitespace is collapsed. Pages with no extractable text (scanned images) are skipped, and a document with no text at all is rejected.
2. Each page is split into chunks of at most 500 characters with a 50-character overlap. The splitter tries paragraph, line, sentence and word boundaries before falling back to a hard split.
3. Chunks are embedded locally with FastEmbed (`BAAI/bge-small-en-v1.5`, 384 dimensions) and upserted to Pinecone in batches of 100, with the text, file name, page number and chunk index stored as metadata.

**Query** (`POST /api/query`)

The question is embedded with the same model, Pinecone returns the nearest chunks, and the top 5 are returned with their text, metadata and score.

More detail is in [`docs/ARCHITECTURE.md`](docs/ARCHITECTURE.md).

## Design decisions

- **Local embeddings.** FastEmbed runs the embedding model in-process (ONNX Runtime), so indexing and search need no paid embedding API.
- **Lazy model loading.** The embedding model loads on first use instead of at start-up, which keeps memory low enough for small free-tier hosts (512 MB).
- **Deterministic chunk IDs.** IDs have the form `<filename>_chunk_<n>`, so re-uploading the same file overwrites its old vectors instead of duplicating them.
- **Overlapping chunks.** The 50-character overlap keeps sentences that cross a chunk boundary retrievable from either side.

## Current status

| Component | Status |
|---|---|
| PDF ingestion, chunking, embeddings, Pinecone storage | Working |
| Semantic search with page numbers and scores | Working |
| Cross-encoder reranking (`services/rerank.py`) | Implemented, not called by the query route |
| LLM answer generation with provider fallback: Groq, OpenAI, Hugging Face, local (`services/llm.py`) | Implemented, not called by the query route |
| Scanned PDFs (OCR) | Not supported |
| Retrieval quality evaluation | Not done yet |

**Next steps:** connect the reranker and LLM service to the query route, and build a small question set with known answer pages to measure retrieval quality (for example recall@5).

## Technology

| Layer | Tools |
|---|---|
| Frontend | React, TypeScript, Vite, Tailwind CSS |
| Backend | Python, FastAPI, Pydantic, pypdf |
| Retrieval | FastEmbed, Pinecone |
| Generation (not yet wired) | Groq, OpenAI, Hugging Face Inference API |

## Repository structure

```text
backend/
  app/
    api/            upload.py and query.py (HTTP routes)
    services/       ingestion, vector store, reranker, LLM service
    config.py       settings from environment variables
  scripts/          Pinecone index creation
  tests/            smoke test
frontend/
  src/              React components and API client
docs/
  ARCHITECTURE.md   pipeline details
start_app.py        starts backend and frontend together
```

## Running locally

Requirements: Python 3.10 or newer, Node.js 18 or newer, a Pinecone account and API key.

**Backend**

```bash
cd backend
python -m venv .venv
source .venv/bin/activate        # Windows: .venv\Scripts\activate
pip install -r requirements.txt
cp .env.example .env             # then fill in your keys
python scripts/create_pinecone_index.py
uvicorn app.main:app --reload --port 8000
```

API documentation is served at `http://localhost:8000/docs`.

**Frontend** (in a second terminal)

```bash
cd frontend
npm install
npm run dev
```

Open `http://localhost:5173`.

## Configuration

Set these in `backend/.env` (see `backend/.env.example`):

```env
PINECONE_API_KEY=your_pinecone_key
PINECONE_INDEX_NAME=your_index_name
PINECONE_REGION=us-east-1
ALLOWED_ORIGINS=http://localhost:5173

# Used by the LLM and reranker services
GROQ_API_KEY=your_groq_key
HUGGINGFACE_API_KEY=your_hf_key
```

Never commit `.env` files or API keys.

## Tests

The backend has a smoke test that imports the app and checks the `/health` endpoint. It needs a reachable Pinecone index, because the vector service connects at start-up:

```bash
cd backend
pytest
```
