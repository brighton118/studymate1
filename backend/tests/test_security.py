import asyncio
from types import SimpleNamespace

import pytest
from fastapi import HTTPException
from fastapi.security import HTTPAuthorizationCredentials

import app.core.security as security


@pytest.fixture(autouse=True)
def stub_firebase_init(monkeypatch):
    monkeypatch.setattr(security, "initialize_firebase_admin", lambda: None)


def test_verify_id_token_returns_decoded_claims(monkeypatch) -> None:
    monkeypatch.setattr(
        security.firebase_auth, "verify_id_token", lambda token: {"uid": "u1", "email": "a@b.com"}
    )
    assert security.verify_id_token("token")["uid"] == "u1"


def test_verify_id_token_invalid_raises_401(monkeypatch) -> None:
    def _boom(token):
        raise ValueError("bad token")

    monkeypatch.setattr(security.firebase_auth, "verify_id_token", _boom)
    with pytest.raises(HTTPException) as exc_info:
        security.verify_id_token("token")
    assert exc_info.value.status_code == 401


def test_get_current_user_missing_credentials_raises_401() -> None:
    request = SimpleNamespace(state=SimpleNamespace())
    with pytest.raises(HTTPException) as exc_info:
        asyncio.run(security.get_current_user(request, None))
    assert exc_info.value.status_code == 401


def test_get_current_user_builds_user_and_ensures_document(monkeypatch) -> None:
    monkeypatch.setattr(
        security,
        "verify_id_token",
        lambda token: {"uid": "u1", "email": "a@b.com", "name": "Ann"},
    )
    ensured: dict = {}
    monkeypatch.setattr(security, "ensure_user_document", lambda user: ensured.update(user))

    request = SimpleNamespace(state=SimpleNamespace())
    credentials = HTTPAuthorizationCredentials(scheme="Bearer", credentials="token")

    user = asyncio.run(security.get_current_user(request, credentials))

    assert user == {"uid": "u1", "email": "a@b.com", "display_name": "Ann"}
    assert ensured == user
    assert request.state.user == user
