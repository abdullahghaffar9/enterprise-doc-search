"""Everything here runs without an account or a network, apart from fetching the two small models once."""
import json
import time
from types import SimpleNamespace

import pytest
from fastapi.testclient import TestClient
from groq import GroqError

from app.config import LIVE, Settings, get_settings
from app.main import app
from app.services import llm, vector
from app.services.ingestion import clean, read_pdf, split

client = TestClient(app)


def pdf(*pages: str) -> bytes:
    """A small real PDF with one line of text on each page."""
    kids = " ".join(f"{4 + 2 * i} 0 R" for i in range(len(pages)))
    parts = ["<</Type/Catalog/Pages 2 0 R>>", f"<</Type/Pages/Count {len(pages)}/Kids[{kids}]>>", "<</Type/Font/Subtype/Type1/BaseFont/Helvetica>>"]
    for i, text in enumerate(pages):
        draw = f"BT /F 12 Tf 20 700 Td ({text}) Tj ET"
        parts += [f"<</Type/Page/Parent 2 0 R/MediaBox[0 0 600 800]/Resources<</Font<</F 3 0 R>>>>/Contents {5 + 2 * i} 0 R>>", f"<</Length {len(draw)}>>stream\n{draw}\nendstream"]
    out, at = b"%PDF-1.4\n", []
    for i, part in enumerate(parts, 1):
        at.append(len(out))
        out += f"{i} 0 obj{part}endobj\n".encode()
    table = "".join(f"{a:010} 00000 n \n" for a in at)
    return out + f"xref\n0 {len(at) + 1}\n0000000000 65535 f \n{table}trailer<</Size {len(at) + 1}/Root 1 0 R>>\nstartxref\n{len(out)}\n%%EOF".encode()


@pytest.fixture(autouse=True)
def nothing_outside(monkeypatch):
    """No test may reach a real account, whatever is in .env."""
    for name in ("groq_api_key", "pinecone_api_key"):
        monkeypatch.setattr(get_settings(), name, "")
    vector.store.cache_clear()
    vector._add_sample.cache_clear()
    llm._client.cache_clear()


def send(content: bytes, name: str = "a.pdf", **form):
    return client.post("/api/upload", files={"file": (name, content, "application/pdf")}, data=form)


def ask(question: str, session: str | None = None):
    return client.post("/api/query", json={"query": question, "session": session})


def says(monkeypatch, reply):
    """Puts a pretend model behind the answers."""
    def create(**_):
        if isinstance(reply, Exception):
            raise reply
        return SimpleNamespace(choices=[SimpleNamespace(message=SimpleNamespace(content=reply))])

    monkeypatch.setattr(llm, "_client", lambda: SimpleNamespace(chat=SimpleNamespace(completions=SimpleNamespace(create=create))))


def test_passages_stay_short_and_lose_nothing():
    text = " ".join(f"Sentence number {i} says something plain." for i in range(200)) + " " + "x" * 2000
    got = split(text, 300, 30)
    assert max(map(len, got)) <= 300
    assert all(any(f"number {i} says" in p for p in got) for i in range(200))
    assert sum(p.count("x") for p in got) >= 2000


def test_clean_mends_what_pdfs_break():
    assert clean("con\ufb01dent hallu-\ncination\n  twice") == "confident hallucination twice"


def test_the_page_comes_back_with_the_answer(monkeypatch):
    up = send(pdf("The office cat is called Biscuit.", "Lunch is served at noon.", "The door code changes on Mondays."))
    assert up.status_code == 200 and up.json()["pages"] == 3
    says(monkeypatch, json.dumps({"found": True, "answer": "At noon.", "passages": [1, 99]}))
    got = ask("When is lunch served?", up.json()["session"]).json()
    assert got["status"] == "answered" and got["answer"] == "At noon."
    assert (got["sources"][0]["page"], got["sources"][0]["cited"]) == (2, True) and sum(s["cited"] for s in got["sources"]) == 1


def test_nobody_else_can_find_an_upload():
    mine = send(pdf("The secret word is marmalade.")).json()["session"]
    other = send(pdf("Bananas are yellow.")).json()["session"]
    assert "marmalade" in ask("What is the secret word?", mine).text
    assert "marmalade" not in ask("What is the secret word?", other).text


def test_a_second_file_joins_the_first():
    first = send(pdf("The boat is red.")).json()["session"]
    assert send(pdf("The plane is blue."), session=first).json()["session"] == first
    said = ask("What colour is it?", first).text
    assert "red" in said and "blue" in said


@pytest.mark.parametrize("session", ["sample", "x", "9999999999-" + "a" * 32, "1000000000-" + "a" * 32])
def test_a_made_up_or_old_session_opens_nothing(session):
    assert ask("Hello?", session).status_code == 410
    assert send(pdf("Some text on a page."), session=session).json()["session"] != session


def test_old_uploads_are_deleted_and_the_sample_is_not():
    old, new = f"{int(time.time()) - 90000}-{'a' * 32}", vector.new_session()
    for name in (old, new, "sample", "something-else"):
        vector.store().add(name, [("1", [0.0] * 384, {"text": "x", "page": 1, "filename": "f"})])
    vector.tidy()
    assert set(vector.store().names()) == {new, "sample", "something-else"}


def test_the_oldest_go_when_there_are_too_many():
    now = int(time.time())
    for i in range(vector.MOST + 5):
        vector.store().add(f"{now - i}-{i:032x}", [("1", [0.0] * 384, {})])
    vector.tidy()
    assert len(vector.store().names()) == vector.MOST and f"{now}-{0:032x}" in vector.store().names()


@pytest.mark.parametrize("content, code", [(b"hello", 400), (b"%PDF-1.4 broken", 422), (pdf(""), 422), (b"%PDF-" + b"0" * (10 * 1024 * 1024), 413)], ids=["not a pdf", "broken", "empty", "too big"])
def test_bad_files_are_refused_with_a_reason(content, code):
    got = send(content)
    assert got.status_code == code and got.json()["detail"].endswith(".")


@pytest.mark.parametrize("reply, status", [
    (json.dumps({"found": False, "answer": "", "passages": []}), "not_found"),
    (json.dumps({"found": True, "answer": "Paris.", "passages": []}), "not_found"),  # Nothing to point at, so not to be believed.
    ('{"found": tr', "unavailable"),
    (GroqError("the daily limit is used up"), "unavailable"),
])
def test_when_there_is_no_answer_the_passages_still_show(monkeypatch, reply, status):
    session = send(pdf("The office cat is called Biscuit.")).json()["session"]
    says(monkeypatch, reply)
    got = ask("What is the capital of France?", session).json()
    assert got["status"] == status and got["answer"] is None and got["sources"]


def test_the_live_page_is_let_in_whatever_the_host_is_set_to():
    assert LIVE in Settings(allowed_origins="https://an-old-address.example").origins()
    assert "*" not in Settings(allowed_origins="*").origins()
    asked = client.options("/api/query", headers={"Origin": LIVE, "Access-Control-Request-Method": "POST", "Access-Control-Request-Headers": "content-type"})
    assert asked.headers["access-control-allow-origin"] == LIVE
    assert "access-control-allow-origin" not in client.get("/health", headers={"Origin": "https://evil.example"}).headers


def test_the_sample_is_ready_to_ask_and_holds_no_uploads():  # Kept as one test because reading the sample is slow.
    send(pdf("The secret word is marmalade."))
    assert "marmalade" not in ask("What is the secret word?").text
    assert client.get("/api/sample.pdf").content.startswith(b"%PDF-")
    assert any(s["page"] == 12 for s in ask("How many flights is training a model like?").json()["sources"])


def test_a_long_pdf_keeps_its_page_numbers():
    pages, passages = read_pdf(pdf(*[f"This is page {i}." for i in range(1, 31)]))
    assert pages == 30 and all(p["text"] == f"This is page {p['page']}." for p in passages)
