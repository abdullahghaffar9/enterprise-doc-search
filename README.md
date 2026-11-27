# Enterprise Document Search

A full-stack Retrieval-Augmented Generation (RAG) application for uploading documents, generating vector embeddings, searching relevant passages, and producing grounded answers with source context.

The project combines a React frontend, a FastAPI backend, Pinecone vector storage, local FastEmbed embeddings, and optional Groq/OpenAI language-model providers.

## Core Features

- Upload and process text-based PDF documents
- Split documents into searchable chunks
- Generate embeddings with FastEmbed
- Store and query vectors in Pinecone
- Retrieve semantically relevant document sections
- Generate answers using Groq or OpenAI
- Display a dark-mode responsive React interface
- Stream responses in the frontend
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
  tests/               Backend test and smoke-test coverage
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

Run backend tests from the `backend` directory:

```bash
pytest
```

## Notes

The repository includes additional troubleshooting and architecture notes under `docs/`. External provider availability and API quotas can affect question answering and embedding setup.
