"""Document Q&A with a hard rule: no supporting quote, no answer."""

import re

from . import prompts as P
from .pipeline import parse_json


def _nums(text):
    return set(re.findall(r"\d+(?:[.,]\d+)?", str(text)))


def _norm(text):
    return re.sub(r"\s+", " ", re.sub(r"[^a-z0-9 ]", " ", str(text).lower())).strip()


def answer(backend, pages, question):
    """pages: list of image bytes. Returns {status, answer, quote, reason}."""
    try:
        transcript = "\n".join(backend.generate([p], P.TRANSCRIBE_FULL, max_tokens=4000) for p in pages)
        data = parse_json(backend.generate(pages, P.doc_qa_prompt(question)))
    except Exception as exc:
        return {"status": "HUMAN_REVIEW", "answer": "", "quote": "",
                "reason": f"model call failed: {exc}"}
    if not data or data.get("abstain") or not str(data.get("answer", "")).strip():
        return {"status": "ABSTAIN", "answer": "", "quote": "",
                "reason": "document does not clearly contain the answer"}
    quote, ans = str(data.get("quote", "")), str(data["answer"])
    if len(_norm(quote)) < 8 or _norm(quote) not in _norm(transcript):
        return {"status": "HUMAN_REVIEW", "answer": ans, "quote": quote,
                "reason": "supporting quote not found in the document text"}
    if not _nums(ans) <= _nums(quote):
        return {"status": "HUMAN_REVIEW", "answer": ans, "quote": quote,
                "reason": "answer contains numbers not in the quote"}
    return {"status": "VERIFIED", "answer": ans, "quote": quote, "reason": ""}
