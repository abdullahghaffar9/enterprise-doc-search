# How DocSearch is built

## Upload, `POST /api/upload`

1. `api/upload.py` reads at most 10 MB and checks that the file is a PDF by its content, not its name.
2. `services/ingestion.py` takes the text out page by page, mends broken words, and cuts it into passages of up to 800 characters, at the end of a sentence where it can. Each passage remembers its page and repeats the last words of the one before.
3. `services/vector.py` turns the passages into vectors and stores them in the visitor's own Pinecone namespace.

The namespace name is the time it was made and 128 random bits, for example `1798329600-5f0c…`. It is the only key to the file, so it is never logged. The time in the name lets the server delete old uploads without keeping a list of them. Pinecone's free plan holds 100 namespaces, so the oldest go first if there are ever too many.

## Question, `POST /api/query`

1. The question becomes a vector, and the 20 nearest passages come back.
2. `services/search.py` reads each passage next to the question with a cross-encoder (`ms-marco-MiniLM-L-4-v2`, 8-bit, on the server's own processor) and keeps the best five.
3. `services/llm.py` asks `gpt-oss-20b` on Groq for a fixed shape: whether the answer was found, the answer, and the numbers of the passages it rests on. The numbers are checked. No valid number means no answer.

The reply is `answered`, `not_found`, or `unavailable` when no answer could be written. The passages are sent in all three cases.

## Choices

| Choice | Why |
|---|---|
| 800-character passages | Tried 500 and 800 on the 45 answerable questions. After re-sorting, 800 had the right page in the top five for 44, and 500 for 42. |
| The small cross-encoder | It scored the same as the full one in about a third of the processor time. The free server has a tenth of a processor. |
| Pinecone makes the vectors | Doing it on the free server would take minutes for a long PDF. Without a Pinecone key, `bge-small-en-v1.5` does it locally. |
| Text from the PDF is treated as data | The model is told to ignore instructions inside passages, it has no tools to misuse, and the page shows its answer as plain text. |

## Known limits

- The 60 questions helped choose the settings above, so the score is a little kinder than on questions nobody has tried.
- Anyone can use the free daily limit up. When that happens, the passages are still shown.
- Pages without text are skipped. A PDF with no text at all is refused.
