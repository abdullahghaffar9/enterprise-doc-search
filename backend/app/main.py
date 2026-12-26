"""DocSearch: ask a PDF a question, get an answer with its pages."""
from contextlib import asynccontextmanager
from threading import Thread

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse

from app.api import query, upload
from app.config import get_settings
from app.logging_config import setup_logging
from app.services.search import reranker
from app.services.vector import SAMPLE_FILE, SAMPLE_NAME, tidy

setup_logging(level="INFO")


def prepare() -> None:
    reranker()  # Fetches the model while the visitor is still typing.
    tidy()


@asynccontextmanager
async def ready(_: FastAPI):
    Thread(target=prepare, daemon=True).start()
    yield


app = FastAPI(title="DocSearch", lifespan=ready)
app.add_middleware(CORSMiddleware, allow_origins=get_settings().origins(), allow_methods=["GET", "POST"], allow_headers=["Content-Type"])
app.include_router(upload.router, prefix="/api/upload")
app.include_router(query.router, prefix="/api/query")


@app.get("/health")
def health() -> dict:
    return {"status": "healthy"}


@app.get("/api/sample.pdf")
def sample() -> FileResponse:
    return FileResponse(SAMPLE_FILE, media_type="application/pdf", filename=SAMPLE_NAME, content_disposition_type="inline")


if __name__ == "__main__":
    import uvicorn

    uvicorn.run(app, host="0.0.0.0", port=get_settings().port)
