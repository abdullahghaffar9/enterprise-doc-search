"""What the API takes in and gives back."""
from typing import Literal, Optional

from pydantic import BaseModel, Field


class UploadResponse(BaseModel):
    session: str  # Only whoever holds this can search the file.
    filename: str
    pages: int
    passages: int


class QueryRequest(BaseModel):
    query: str = Field(..., min_length=1, max_length=500)
    session: Optional[str] = Field(None, max_length=64)  # None asks the sample document.


class Source(BaseModel):
    text: str
    filename: str
    page: int
    cited: bool


class QueryResponse(BaseModel):
    # unavailable: the passages are there, but no answer could be written, for example when the free daily limit is used up.
    status: Literal["answered", "not_found", "unavailable"]
    answer: Optional[str] = None
    sources: list[Source] = Field(default_factory=list)
