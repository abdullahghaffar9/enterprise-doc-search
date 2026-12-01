# Architecture

## Ingestion (`POST /api/upload`)

1. `api/upload.py` accepts a PDF (other file types are rejected with 400).
2. `services/ingestion.py` extracts text page by page with `pypdf`, joins hyphenated line breaks, collapses whitespace, and splits each page into chunks of at most 500 characters with a 50-character overlap. It tries paragraph, line, sentence and word boundaries before falling back to a hard split. Pages with no extractable text (scanned images) are skipped; a document with no text at all is rejected.
3. `services/vector.py` embeds the chunks with FastEmbed (`BAAI/bge-small-en-v1.5`, 384 dimensions, loaded lazily on first use to keep start-up memory low on small hosts) and upserts them to Pinecone in batches of 100. Chunk IDs are `<filename>_chunk_<n>`, so uploading the same file again overwrites its old vectors. The chunk text, file name, page number and chunk index are stored as metadata.

## Query (`POST /api/query/`)

1. The question is embedded with the same model and Pinecone returns the nearest chunks (5, or 20 when `rerank` is requested).
2. The top 5 passages are returned with their text, metadata and similarity score.

## Not yet connected

- `services/rerank.py`: re-scores candidates with the `cross-encoder/ms-marco-MiniLM-L-6-v2` model through the Hugging Face inference API and keeps the vector-search order if that call fails.
- `services/llm.py`: builds a grounded prompt from the retrieved passages and tries Groq, OpenAI, Hugging Face or a local fallback in turn.

Both services are created at start-up but the query route does not call them yet.

## Configuration and logging

Settings come from `backend/.env` (see `backend/.env.example`). CORS origins are read from `ALLOWED_ORIGINS`. All modules log through the standard `logging` setup in `app/logging_config.py`.

## Frontend

React + TypeScript + Vite + Tailwind. `src/lib/api.ts` talks to the two endpoints; `App.tsx` renders `FileUpload` and `SearchDashboard`, which shows each result with a typing animation.
