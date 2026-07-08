import app.services.embeddings as embeddings


def test_get_embedding_function_uses_configured_model(monkeypatch) -> None:
    captured: dict = {}

    class FakeEmbeddingFunction:
        def __init__(self, model_name: str) -> None:
            captured["model_name"] = model_name

    monkeypatch.setattr(embeddings, "SentenceTransformerEmbeddingFunction", FakeEmbeddingFunction)
    monkeypatch.setattr(embeddings.settings, "embedding_model", "test-model")

    result = embeddings.get_embedding_function()

    assert isinstance(result, FakeEmbeddingFunction)
    assert captured["model_name"] == "test-model"
