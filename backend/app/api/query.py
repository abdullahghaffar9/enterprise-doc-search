"""Question in, answer with its pages out."""
import logging

from fastapi import APIRouter, HTTPException

from app.schemas import QueryRequest, QueryResponse, Source
from app.services.llm import write
from app.services.search import search
from app.services.vector import SAMPLE, is_live

logger = logging.getLogger(__name__)
router = APIRouter()


@router.post("", response_model=QueryResponse)
def query(request: QueryRequest) -> QueryResponse:
    if request.session and not is_live(request.session):
        raise HTTPException(410, "Your upload has been deleted. Files are only kept for a day, so add it again.")
    try:
        found = search(request.session or SAMPLE, request.query)
    except Exception as e:
        logger.exception("Search failed")
        raise HTTPException(503, "The search isn't answering. Try again in a minute.") from e
    if not found:
        return QueryResponse(status="not_found")
    said = write(request.query, [f["text"] for f in found])
    used = said[1] if said else []
    return QueryResponse(
        status="unavailable" if said is None else "answered" if said[0] else "not_found",
        answer=said[0] if said and said[0] else None,
        sources=[Source(text=f["text"], filename=f["filename"], page=int(f["page"]), cited=i in used) for i, f in enumerate(found)],
    )
