# Enterprise Document Search

A full-stack semantic search application for PDF documents. You upload a PDF, the backend splits it into chunks, embeds them locally with FastEmbed and stores them in Pinecone; a question then returns the most relevant passages with their source page and similarity score.

The backend also contains the generation side of a RAG pipeline: an LLM service (Groq, OpenAI, Hugging Face or a local fallback) and a cross-encoder reranker. Both are initialised at startup but are **not yet connected to the query endpoint**, so the current answers are retrieved passages rather than generated text. Connecting them is the next step.

## Core Features

- Upload and process text-based PDF documents
- Split documents into searchable chunks
- Generate embeddings with FastEmbed
- Store and query vectors in Pinecone
- Retrieve semantically relevant document sections, with page numbers and scores
- Display a dark-mode responsive React interface (results are revealed with a typing animation)
- Answer generation (Groq / OpenAI / Hugging Face) and cross-encoder reranking implemented in `backend/app/services/`, not yet wired into the query route
- Reset and recreate the vector index with provided scripts

## Technology Stack

**Frontend**

- React
- TypeScript
- Vite
- Tailwind CSS

**Backend**

- Python
- FastAPI
- Pydantic
- FastEmbed
- Pinecone
- Groq and OpenAI SDKs
- PyPDF

## Repository Structure

```text
backend/
  app/                 FastAPI routes, services, and schemas
  scripts/             Pinecone setup utilities
  tests/               Backend smoke test
frontend/
  src/                 React application source
docs/                  Additional technical documentation
scripts/               Environment setup helpers
start_app.py           Starts the backend and frontend together
```

## Prerequisites

- Python 3.10 or newer
- Node.js 18 or newer
- npm
- A Pinecone account and API key
- A Groq or OpenAI API key

## Local Setup

### Backend

```bash
cd backend
python -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
cp .env.example .env
```

Add credentials and configuration to `backend/.env`.

Start the API:

```bash
uvicorn app.main:app --reload --port 8000
```

The API documentation is available at `http://localhost:8000/docs`.

### Frontend

In a separate terminal:

```bash
cd frontend
npm install
npm run dev
```

Open `http://localhost:5173`.

## Environment Variables

Configure the backend with values such as:

```env
PINECONE_API_KEY=your_pinecone_key
PINECONE_INDEX_NAME=your_index_name
PINECONE_REGION=us-east-1

GROQ_API_KEY=your_groq_key
GROQ_MODEL=llama-3.1-8b-instant

# Optional
OPENAI_API_KEY=your_openai_key
ALLOWED_ORIGINS=http://localhost:5173
```

Do not commit `.env` files or API credentials.

## Pinecone Index Setup

If the configured Pinecone index does not exist, initialize it with the backend script:

```bash
cd backend
python scripts/create_pinecone_index.py
```

## Tests

The backend has a smoke test that imports the app and checks the `/health` endpoint. Run it from the `backend` directory:

```bash
pytest
```

## Notes

How the pipeline works is described in `docs/ARCHITECTURE.md`. External provider availability and API quotas can affect question answering and embedding setup.
