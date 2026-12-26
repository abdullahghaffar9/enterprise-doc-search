"""Turns a PDF into short passages that remember their page."""
import io
import re
import unicodedata

from pypdf import PdfReader
from pypdf.errors import PyPdfError

SIZE, OVERLAP = 800, 80


def split(text: str, size: int = SIZE, overlap: int = OVERLAP) -> list[str]:
    """Cuts at the end of a sentence where it can, otherwise between words. Each passage repeats the last words of the one before."""
    pieces: list[str] = []
    for sentence in re.split(r"(?<=[.!?;:]) ", text):
        while len(sentence) > size:
            cut = sentence.rfind(" ", 1, size + 1)
            cut = cut if cut > 0 else size
            pieces.append(sentence[:cut])
            sentence = sentence[cut:].lstrip()
        if sentence:
            pieces.append(sentence)
    passages: list[str] = []
    for piece in pieces:
        if passages and len(passages[-1]) + 1 + len(piece) <= size:
            passages[-1] += " " + piece
        else:
            tail = passages[-1][-overlap:].partition(" ")[2] if passages else ""
            passages.append(f"{tail} {piece}" if tail and len(tail) + 1 + len(piece) <= size else piece)
    return passages


def clean(text: str) -> str:
    text = unicodedata.normalize("NFKC", text).replace("\0", "")  # PDFs often join "fi" into one letter that no question would contain.
    return re.sub(r"\s+", " ", re.sub(r"(?<=\w)-\n(?=[a-z])", "", text)).strip()


def read_pdf(content: bytes, size: int = SIZE, overlap: int = OVERLAP) -> tuple[int, list[dict]]:
    """How many pages it has, and its passages. Raises ValueError with words a visitor can read."""
    try:
        reader = PdfReader(io.BytesIO(content))
        if reader.is_encrypted and not reader.decrypt(""):
            raise ValueError("That PDF is locked with a password.")
        texts = [clean(page.extract_text() or "") for page in reader.pages]
    except (PyPdfError, KeyError, TypeError, AttributeError, RecursionError) as e:
        raise ValueError("That PDF couldn't be read. It may be damaged.") from e
    passages = [{"text": t, "page": n} for n, text in enumerate(texts, 1) for t in split(text, size, overlap)]
    if not passages:
        raise ValueError("There is no text in that PDF. It may be a scan.")
    return len(texts), passages
