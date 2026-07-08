import pytest
from fastapi import HTTPException

import app.services.notes as notes_service
from app.services.notes import (
    create_note_for_user,
    delete_note_for_user,
    get_note_for_user,
    list_notes_for_user,
    replace_note_chunks,
    update_note_for_user,
)
from fakes import FakeFirestore


@pytest.fixture
def db() -> FakeFirestore:
    return FakeFirestore()


@pytest.fixture(autouse=True)
def stub_chroma(monkeypatch):
    """Prevent the note service from touching ChromaDB."""
    upserts: list = []
    deletes: list = []
    monkeypatch.setattr(notes_service, "upsert_note_chunks", lambda chunks: upserts.append(chunks))
    monkeypatch.setattr(notes_service, "delete_note_chunks", lambda user_id, note_id: deletes.append((user_id, note_id)))
    return {"upserts": upserts, "deletes": deletes}


PAYLOAD = {
    "title": "Photosynthesis",
    "course": "Biology",
    "topic": "Plants",
    "content": "Plants convert light into chemical energy.",
}


def test_create_note_persists_note_and_chunks(db, stub_chroma) -> None:
    note = create_note_for_user(PAYLOAD, "user-1", db)

    assert note["id"].startswith("note_")
    assert note["user_id"] == "user-1"
    assert note["created_at"] == note["updated_at"]
    stored = db.collection("notes").document(note["id"]).get().to_dict()
    assert stored["title"] == "Photosynthesis"
    # replace_note_chunks writes chunks to Firestore and upserts into Chroma.
    assert len(db.collection("note_chunks").docs) >= 1
    assert stub_chroma["upserts"]


def test_get_note_for_user_returns_owned_note(db, stub_chroma) -> None:
    created = create_note_for_user(PAYLOAD, "user-1", db)
    fetched = get_note_for_user(created["id"], "user-1", db)
    assert fetched["id"] == created["id"]


def test_get_note_for_user_missing_raises_404(db) -> None:
    with pytest.raises(HTTPException) as exc_info:
        get_note_for_user("missing", "user-1", db)
    assert exc_info.value.status_code == 404


def test_get_note_for_user_wrong_owner_raises_404(db, stub_chroma) -> None:
    created = create_note_for_user(PAYLOAD, "user-1", db)
    with pytest.raises(HTTPException) as exc_info:
        get_note_for_user(created["id"], "intruder", db)
    assert exc_info.value.status_code == 404


def test_list_notes_orders_by_updated_at_descending(db, stub_chroma) -> None:
    first = create_note_for_user({**PAYLOAD, "title": "First"}, "user-1", db)
    second = create_note_for_user({**PAYLOAD, "title": "Second"}, "user-1", db)
    # Force a deterministic ordering by updated_at.
    db.collection("notes").document(first["id"]).update({"updated_at": "2024-01-01T00:00:00+00:00"})
    db.collection("notes").document(second["id"]).update({"updated_at": "2024-06-01T00:00:00+00:00"})
    create_note_for_user({**PAYLOAD, "title": "Other user"}, "user-2", db)

    notes = list_notes_for_user("user-1", db)
    assert [note["title"] for note in notes] == ["Second", "First"]


def test_update_note_changes_fields_and_keeps_created_at(db, stub_chroma) -> None:
    created = create_note_for_user(PAYLOAD, "user-1", db)
    updated = update_note_for_user(
        created["id"],
        {"title": "New title", "course": None, "topic": None, "content": "New content."},
        "user-1",
        db,
    )
    assert updated["title"] == "New title"
    assert updated["created_at"] == created["created_at"]
    assert updated["updated_at"] >= created["updated_at"]


def test_update_note_wrong_owner_raises_404(db, stub_chroma) -> None:
    created = create_note_for_user(PAYLOAD, "user-1", db)
    with pytest.raises(HTTPException) as exc_info:
        update_note_for_user(created["id"], PAYLOAD, "intruder", db)
    assert exc_info.value.status_code == 404


def test_delete_note_removes_note_chunks_and_outputs(db, stub_chroma) -> None:
    created = create_note_for_user(PAYLOAD, "user-1", db)
    note_id = created["id"]
    db.collection("ai_outputs").document("out-1").set(
        {"user_id": "user-1", "note_id": note_id, "type": "summary"}
    )

    delete_note_for_user(note_id, "user-1", db)

    assert note_id not in db.collection("notes").docs
    assert db.collection("note_chunks").docs == {}
    assert db.collection("ai_outputs").docs == {}
    assert ("user-1", note_id) in stub_chroma["deletes"]


def test_replace_note_chunks_replaces_previous_chunks(db, stub_chroma) -> None:
    note = create_note_for_user(PAYLOAD, "user-1", db)
    first_chunk_ids = set(db.collection("note_chunks").docs)

    note["content"] = "Completely different content for the note."
    chunks = replace_note_chunks(note, db)

    new_chunk_ids = set(db.collection("note_chunks").docs)
    assert chunks
    assert new_chunk_ids.isdisjoint(first_chunk_ids)
    for chunk in chunks:
        assert chunk["user_id"] == "user-1"
        assert chunk["note_id"] == note["id"]
        assert chunk["metadata"]["source"] == "note"
