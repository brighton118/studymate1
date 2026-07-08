import app.services.chroma_service as chroma_service
from fakes import FakeChromaCollection


def test_upsert_note_chunks_noop_for_empty(monkeypatch) -> None:
    collection = FakeChromaCollection()

    def _fail() -> FakeChromaCollection:
        raise AssertionError("collection should not be fetched for empty chunks")

    monkeypatch.setattr(chroma_service, "get_notes_collection", _fail)
    chroma_service.upsert_note_chunks([])
    assert collection.upserts == []


def test_upsert_note_chunks_sends_parallel_lists(monkeypatch) -> None:
    collection = FakeChromaCollection()
    monkeypatch.setattr(chroma_service, "get_notes_collection", lambda: collection)

    chunks = [
        {"id": "c1", "chunk_text": "one", "metadata": {"note_id": "n1"}},
        {"id": "c2", "chunk_text": "two", "metadata": {"note_id": "n1"}},
    ]
    chroma_service.upsert_note_chunks(chunks)

    assert collection.upserts == [
        {
            "ids": ["c1", "c2"],
            "documents": ["one", "two"],
            "metadatas": [{"note_id": "n1"}, {"note_id": "n1"}],
        }
    ]


def test_delete_note_chunks_uses_composite_where(monkeypatch) -> None:
    collection = FakeChromaCollection()
    monkeypatch.setattr(chroma_service, "get_notes_collection", lambda: collection)

    chroma_service.delete_note_chunks("u1", "n1")

    assert collection.deletes == [
        {"where": {"$and": [{"user_id": "u1"}, {"note_id": "n1"}]}}
    ]
