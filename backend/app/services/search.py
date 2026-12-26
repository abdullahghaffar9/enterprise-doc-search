"""Finds the passages that answer a question: a quick search by meaning, then a slower model that reads each one next to the question."""
import threading
from functools import lru_cache

from fastembed.common.model_description import ModelSource
from fastembed.rerank.cross_encoder import TextCrossEncoder

from app.services.vector import SAMPLE, ready_sample, store

WIDE, KEEP = 20, 5
_one_at_a_time = threading.Lock()  # Two of these at once would not fit in a free server's 512 MB.


# The small, 8-bit version found the right page as often as the full one in a third of the time, which matters on a tenth of a processor.
RERANKER = "Xenova/ms-marco-MiniLM-L-4-v2"
TextCrossEncoder.add_custom_model(model=RERANKER, sources=ModelSource(hf=RERANKER), model_file="onnx/model_quantized.onnx")


@lru_cache
def reranker() -> TextCrossEncoder:
    return TextCrossEncoder(RERANKER, threads=1)


def search(space: str, question: str) -> list[dict]:
    if space == SAMPLE:
        ready_sample()
    found = store().find(space, store().embed([question], question=True)[0], WIDE)
    if len(found) > 1:
        with _one_at_a_time:
            scores = list(reranker().rerank(question, [f["text"] for f in found], batch_size=1))
        found = [f for _, f in sorted(zip(scores, found), key=lambda pair: -pair[0])]
    return found[:KEEP]
