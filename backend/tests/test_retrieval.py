import app.services.retrieval as retrieval
from app.services.retrieval import RetrievedChunk, build_context, retrieve_note_chunks
from fakes import FakeChromaCollection


def test_retrieve_note_chunks_filters_by_distance_threshold(monkeypatch) -> None:
    query_result = {
        "ids": [["c1", "c2", "c3"]],
        "documents": [["near", "far", "edge"]],
        "metadatas": [[{"note_id": "n1"}, {"note_id": "n1"}, None]],
        "distances": [[0.1, 0.9, 0.5]],
    }
    collection = FakeChromaCollection(query_result=query_result)
    monkeypatch.setattr(retrieval, "get_notes_collection", lambda: collection)

    chunks = retrieve_note_chunks(
        user_id="u1",
        note_id="n1",
        question="what?",
        top_k=3,
        distance_threshold=0.8,
    )

    assert [chunk.id for chunk in chunks] == ["c1", "c3"]
    assert chunks[0].text == "near"
    assert chunks[1].metadata == {}
    assert collection.queries[0]["n_results"] == 3
    assert collection.queries[0]["where"] == {"$and": [{"user_id": "u1"}, {"note_id": "n1"}]}


def test_retrieve_note_chunks_handles_empty_result(monkeypatch) -> None:
    collection = FakeChromaCollection(query_result={})
    monkeypatch.setattr(retrieval, "get_notes_collection", lambda: collection)

    chunks = retrieve_note_chunks(
        user_id="u1",
        note_id="n1",
        question="what?",
        top_k=5,
        distance_threshold=0.8,
    )
    assert chunks == []


def test_build_context_formats_sources_and_uses_fallbacks() -> None:
    chunks = [
        RetrievedChunk(
            id="c1",
            text="First chunk.",
            distance=0.2,
            metadata={
                "title": "Networks",
                "course": "AI",
                "topic": "Backprop",
                "chunk_index": 0,
                "note_id": "n1",
            },
        ),
        RetrievedChunk(id="c2", text="Second chunk.", distance=None, metadata={}),
    ]

    context, sources = build_context(chunks)

    assert "[Source 1: Networks | AI | Backprop | chunk 0]" in context
    assert "First chunk." in context
    assert "[Source 2: Untitled note | No course | No topic | chunk None]" in context
    assert sources[0]["source_number"] == 1
    assert sources[0]["chunk_id"] == "c1"
    assert sources[0]["note_id"] == "n1"
    assert sources[1]["title"] == "Untitled note"
    assert sources[1]["distance"] is None


def test_build_context_empty_returns_empty_string() -> None:
    context, sources = build_context([])
    assert context == ""
    assert sources == []
