# DocSearch

Ask a PDF a question. The answer comes with the pages it was found on, and when the document doesn't hold the answer, it says so.

**[Try it](https://enterprise-docsearch-abdullah.vercel.app)** with the sample document, or with a PDF of your own. The free server sleeps between visits, so the first answer can take a minute.

## How it works

```mermaid
flowchart LR
    A[PDF] --> B[Passages<br/>with page numbers]
    B --> C[(Pinecone<br/>one namespace per visitor)]
    Q[Question] --> D[20 nearest passages]
    C --> D
    D --> E[Re-sorted by a cross-encoder<br/>best 5 kept]
    E --> F[Answer written<br/>from those 5 only]
    F --> G[Answer, pages, passages]
```

- **Every upload is private.** The server hands each visitor a random key, and only that key opens their files. Uploads stop being searchable after a day and are then deleted.
- **The search has two steps.** A fast search by meaning brings back 20 passages. A small model then reads each one next to the question and keeps the best five.
- **The answer has to point at its passages.** The model may only use the five passages, and returns which ones it used. An answer that points at nothing is thrown away.
- **It still works when the free limit runs out.** The passages and pages are shown without a written answer.

The details, and why it is built this way, are in [docs/ARCHITECTURE.md](docs/ARCHITECTURE.md).

## Does it work?

60 questions about three public documents, 144 pages in all. The documents answer 45 of them. The other 15 sound as if they should be in there and aren't.

| | |
|---|---|
| Right page among the five passages | 44 of 45 |
| Right answer | 40 of 45 |
| Points at the right page | 42 of 45 |
| Says it doesn't know when the documents don't | 14 of 15 |

An answer counts as wrong if it leaves something out or isn't taken from the pages, even when it is true. The one it should have refused: asked for a deadline that doesn't exist, it gave the document's publication date.

Measured on 27 December 2026 on one computer, with `bge-small-en-v1.5` making the vectors and `gpt-oss-20b` writing the answers. The questions were written for this project and also used to choose its settings. Every question, answer and mark is in [eval](eval).

## Run it

You need Python 3.10 or newer and Node 20 or newer. It starts with no accounts and no keys: passages stay in memory and are shown without a written answer.

```bash
cd backend
python -m venv .venv
source .venv/bin/activate        # Windows: .venv\Scripts\activate
pip install -r requirements.txt
uvicorn app.main:app --port 8000
```

```bash
cd frontend
npm install
npm run dev                      # http://localhost:5173
```

For written answers and lasting storage, copy `backend/.env.example` to `backend/.env` and add a free [Groq](https://console.groq.com) key and a free [Pinecone](https://app.pinecone.io) key. `python -m scripts.create_pinecone_index` makes the index.

## Test it

```bash
cd backend && pip install -r requirements-dev.txt && pytest    # the server, with no accounts
python eval/score.py http://localhost:8000                     # all 60 questions, against a running server
```

## Limits

PDFs up to 10 MB with real text in them. Scans are refused. Questions about a whole document, such as "summarise this", work badly, because only five passages are read.

The documents in `eval/documents` and `backend/sample.pdf` are public domain publications of the US National Institute of Standards and Technology.
