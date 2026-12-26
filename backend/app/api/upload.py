"""Takes a PDF, and puts its passages where only this visitor can search them."""
import logging
from typing import Optional

from fastapi import APIRouter, File, Form, HTTPException, UploadFile

from app.config import get_settings
from app.schemas import UploadResponse
from app.services.ingestion import read_pdf
from app.services.vector import add_file, is_live, new_session, tidy

logger = logging.getLogger(__name__)
router = APIRouter()


@router.post("", response_model=UploadResponse)
def upload(file: UploadFile = File(...), session: Optional[str] = Form(None)) -> UploadResponse:
    s = get_settings()
    content = file.file.read(s.max_file_mb * 1024 * 1024 + 1)
    if len(content) > s.max_file_mb * 1024 * 1024:
        raise HTTPException(413, f"That file is over {s.max_file_mb} MB. Try a smaller one.")
    if not content.startswith(b"%PDF-"):
        raise HTTPException(400, "That isn't a PDF.")
    try:
        pages, passages = read_pdf(content)
    except ValueError as e:
        raise HTTPException(422, str(e)) from e
    if len(passages) > s.max_passages:
        raise HTTPException(413, "That document is too long for this free server. Try one under about 200 pages.")

    name = (file.filename or "document.pdf")[:120]
    session = session if session and is_live(session) else new_session()
    try:
        tidy()
        add_file(session, name, content, passages)
    except Exception as e:
        logger.exception("Storing passages failed")
        raise HTTPException(503, "The document couldn't be stored. Try again in a minute.") from e
    return UploadResponse(session=session, filename=name, pages=pages, passages=len(passages))
