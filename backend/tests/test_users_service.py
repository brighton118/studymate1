from app.services.users import ensure_user_document
from fakes import FakeFirestore


def test_ensure_user_document_creates_new_user() -> None:
    db = FakeFirestore()
    user = {"uid": "u1", "email": "a@b.com", "display_name": "Ann"}

    result = ensure_user_document(user, db)

    assert result["uid"] == "u1"
    assert result["email"] == "a@b.com"
    assert result["display_name"] == "Ann"
    assert result["role"] == "student"
    assert result["created_at"] == result["updated_at"]
    assert db.collection("users").document("u1").get().exists


def test_ensure_user_document_updates_existing_user() -> None:
    db = FakeFirestore()
    db.collection("users").document("u1").set(
        {
            "uid": "u1",
            "email": "a@b.com",
            "display_name": "Ann",
            "role": "student",
            "created_at": "2024-01-01T00:00:00+00:00",
            "updated_at": "2024-01-01T00:00:00+00:00",
        }
    )

    result = ensure_user_document({"uid": "u1"}, db)

    assert result["created_at"] == "2024-01-01T00:00:00+00:00"
    assert result["updated_at"] != "2024-01-01T00:00:00+00:00"
    # Existing profile fields are preserved.
    assert result["email"] == "a@b.com"
    assert db.collection("users").document("u1").get().to_dict()["updated_at"] == result["updated_at"]
