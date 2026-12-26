"""Asks a running DocSearch all 60 questions and counts how often it finds the page, answers, and admits it doesn't know.

    python eval/score.py http://localhost:8000

Needs httpx. Answers are saved to eval/answers.json as they arrive, so it can be stopped and carried on, for example the next day
when the free limit is used up. Whether an answer is right is for a person to say: read each one and set "right" to true or false."""
import json
import sys
import time
from pathlib import Path

import httpx

HERE = Path(__file__).parent
FILES = {"ai-rmf.pdf": HERE / "documents/ai-rmf.pdf", "csf-2.pdf": HERE / "documents/csf-2.pdf", "genai-profile.pdf": HERE.parent / "backend/sample.pdf"}


def is_right_page(source: dict, q: dict) -> bool:
    return source["filename"] == q["document"] and source["page"] in q["pages"]


def summary(rows: list[dict]) -> str:
    real = [r for r in rows if r["document"]]
    trick = [r for r in rows if not r["document"]]
    done = [r for r in rows if r["status"] != "unavailable"]
    answered = [r for r in real if r["status"] == "answered"]
    lines = [
        f"Right page among the five passages: {sum(any(is_right_page(s, r) for s in r['sources']) for r in real)} of {len(real)}",
        f"Right page first: {sum(is_right_page(r['sources'][0], r) for r in real)} of {len(real)}",
        f"Answered: {len(answered)} of {len(real)}",
        f"Pointed at the right page: {sum(any(is_right_page(s, r) for s in r['sources'] if s['cited']) for r in answered)} of {len(real)}",
        f"Said it doesn't know when the documents don't: {sum(r['status'] == 'not_found' for r in trick)} of {len(trick)}",
    ]
    marked = [r for r in answered if r.get("right") is not None]
    if marked:
        lines.append(f"Answer right, read by a person: {sum(r['right'] for r in marked)} of {len(real)} ({len(answered) - len(marked)} not read yet)")
    if len(done) < len(rows):
        lines.append(f"No answer could be written for {len(rows) - len(done)} questions. Run this again to fill them in.")
    return "\n".join(lines)


def main(base: str, out: Path) -> None:
    rows = {r["question"]: r for r in json.loads(out.read_text("utf8"))} if out.exists() else {}
    questions = json.loads((HERE / "questions.json").read_text("utf8"))
    with httpx.Client(base_url=base, timeout=300) as web:
        session = None
        for name, path in FILES.items():
            reply = web.post("/api/upload", files={"file": (name, path.read_bytes(), "application/pdf")}, data={"session": session} if session else {})
            session = reply.raise_for_status().json()["session"]
        limited = 0
        for q in questions:
            if rows.get(q["question"], {}).get("status", "unavailable") != "unavailable":
                continue
            for wait in (0, 30, 60):  # The free plan also has a limit for each minute.
                time.sleep(0 if limited > 2 else wait)
                got = web.post("/api/query", json={"query": q["question"], "session": session}).raise_for_status().json()
                if got["status"] != "unavailable":
                    break
            limited = limited + 1 if got["status"] == "unavailable" else 0
            rows[q["question"]] = {**q, "expected": q["answer"], **got}
            out.write_text(json.dumps([rows[x["question"]] for x in questions if x["question"] in rows], indent=1, ensure_ascii=False), "utf8")
            print(got["status"], "|", q["question"], "|", got["answer"], flush=True)
    print("\n" + summary(list(rows.values())))


if __name__ == "__main__":
    main(sys.argv[1], Path(sys.argv[2]) if len(sys.argv) > 2 else HERE / "answers.json")
