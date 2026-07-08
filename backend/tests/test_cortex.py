import asyncio

import httpx
import pytest
from fastapi import HTTPException

import app.services.cortex as cortex


def test_extract_text_joins_parts() -> None:
    payload = {
        "candidates": [
            {"content": {"parts": [{"text": "Hello "}, {"text": "world"}]}}
        ]
    }
    assert cortex._extract_text(payload) == "Hello world"


def test_extract_text_returns_empty_without_candidates() -> None:
    assert cortex._extract_text({"candidates": []}) == ""
    assert cortex._extract_text({}) == ""


@pytest.mark.parametrize(
    "status_code, expected_status",
    [(401, 401), (403, 403), (429, 429), (500, 502), (503, 502), (418, 502)],
)
def test_raise_clean_error_maps_status_codes(status_code, expected_status) -> None:
    response = httpx.Response(status_code=status_code)
    with pytest.raises(HTTPException) as exc_info:
        cortex._raise_clean_error(response)
    assert exc_info.value.status_code == expected_status


class _FakeAsyncClient:
    def __init__(self, *, response=None, exc=None):
        self._response = response
        self._exc = exc
        self.requested: dict = {}

    async def __aenter__(self):
        return self

    async def __aexit__(self, *args):
        return False

    async def post(self, url, headers=None, json=None):
        self.requested.update({"url": url, "headers": headers, "json": json})
        if self._exc is not None:
            raise self._exc
        return self._response


def _install_client(monkeypatch, client: _FakeAsyncClient) -> None:
    monkeypatch.setattr(cortex.httpx, "AsyncClient", lambda **kwargs: client)


def test_generate_content_success(monkeypatch) -> None:
    raw = {
        "candidates": [{"content": {"parts": [{"text": "Answer."}]}}],
        "usageMetadata": {"totalTokenCount": 12},
    }
    client = _FakeAsyncClient(response=httpx.Response(200, json=raw))
    _install_client(monkeypatch, client)

    result = asyncio.run(cortex.generate_content("Q?", temperature=0.5, max_output_tokens=100))

    assert result["text"] == "Answer."
    assert result["raw"] == raw
    assert result["usage_metadata"] == {"totalTokenCount": 12}
    assert client.requested["url"].endswith(":generateContent")
    assert client.requested["headers"]["x-api-key"]
    body = client.requested["json"]
    assert body["contents"][0]["parts"][0]["text"] == "Q?"
    assert body["generationConfig"] == {"temperature": 0.5, "maxOutputTokens": 100}


def test_generate_content_empty_response_raises(monkeypatch) -> None:
    raw = {"candidates": [{"content": {"parts": [{"text": ""}]}}]}
    _install_client(monkeypatch, _FakeAsyncClient(response=httpx.Response(200, json=raw)))
    with pytest.raises(HTTPException) as exc_info:
        asyncio.run(cortex.generate_content("Q?"))
    assert exc_info.value.status_code == 502
    assert "empty" in exc_info.value.detail.lower()


def test_generate_content_http_error_status(monkeypatch) -> None:
    _install_client(monkeypatch, _FakeAsyncClient(response=httpx.Response(401, json={})))
    with pytest.raises(HTTPException) as exc_info:
        asyncio.run(cortex.generate_content("Q?"))
    assert exc_info.value.status_code == 401


def test_generate_content_timeout(monkeypatch) -> None:
    _install_client(monkeypatch, _FakeAsyncClient(exc=httpx.TimeoutException("slow")))
    with pytest.raises(HTTPException) as exc_info:
        asyncio.run(cortex.generate_content("Q?"))
    assert exc_info.value.status_code == 504


def test_generate_content_transport_error(monkeypatch) -> None:
    _install_client(monkeypatch, _FakeAsyncClient(exc=httpx.ConnectError("boom")))
    with pytest.raises(HTTPException) as exc_info:
        asyncio.run(cortex.generate_content("Q?"))
    assert exc_info.value.status_code == 502
    assert "reach" in exc_info.value.detail.lower()
