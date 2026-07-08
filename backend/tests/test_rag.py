import asyncio

import app.services.rag as rag
from app.services.rag import NO_CONTEXT_ANSWER, answer_question_from_note
from app.services.retrieval import RetrievedChunk

NOTE = {"id": "n1", "title": "Networks"}


def test_answer_returns_fallback_when_no_context(monkeypatch) -> None:
    monkeypatch.setattr(rag, "retrieve_note_chunks", lambda **kwargs: [])

    async def _fail(*args, **kwargs):
        raise AssertionError("generate_content must not run without context")

    monkeypatch.setattr(rag, "generate_content", _fail)

    result = asyncio.run(
        answer_question_from_note(
            note=NOTE,
            user_id="u1",
            question="What is backprop?",
            top_k=3,
            distance_threshold=0.8,
        )
    )

    assert result["answer"] == NO_CONTEXT_ANSWER
    assert result["context_used"] is None
    assert result["sources"] == []
    assert "What is backprop?" in result["prompt"]


def test_answer_uses_cortex_when_context_available(monkeypatch) -> None:
    chunk = RetrievedChunk(
        id="c1",
        text="Backprop propagates errors backward.",
        distance=0.1,
        metadata={"title": "Networks", "note_id": "n1", "chunk_index": 0},
    )
    monkeypatch.setattr(rag, "retrieve_note_chunks", lambda **kwargs: [chunk])

    captured: dict = {}

    async def fake_generate_content(prompt, *, temperature, max_output_tokens):
        captured["prompt"] = prompt
        captured["temperature"] = temperature
        captured["max_output_tokens"] = max_output_tokens
        return {"text": "It sends errors backward."}

    monkeypatch.setattr(rag, "generate_content", fake_generate_content)

    result = asyncio.run(
        answer_question_from_note(
            note=NOTE,
            user_id="u1",
            question="What is backprop?",
            top_k=3,
            distance_threshold=0.8,
        )
    )

    assert result["answer"] == "It sends errors backward."
    assert "Backprop propagates errors backward." in result["context_used"]
    assert result["sources"][0]["chunk_id"] == "c1"
    assert captured["temperature"] == 0.2
    assert captured["max_output_tokens"] == 900
    assert "Backprop propagates errors backward." in captured["prompt"]
