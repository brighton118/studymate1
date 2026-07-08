from app.core.config import Settings, normalize_private_key


def _settings(**overrides) -> Settings:
    base = {
        "CORS_ORIGINS": "http://a.com, http://b.com ,",
        "FIREBASE_PROJECT_ID": "proj",
        "FIREBASE_CLIENT_EMAIL": "svc@proj.iam.gserviceaccount.com",
        "FIREBASE_PRIVATE_KEY": '"-----BEGIN PRIVATE KEY-----\\nabc\\n-----END PRIVATE KEY-----\\n"',
        "CORTEX_URL": "https://cortex.example.test",
        "CORTEX_API_KEY": "key",
    }
    base.update(overrides)
    return Settings(**base)


def test_cors_origins_list_splits_and_strips_blanks() -> None:
    settings = _settings()
    assert settings.cors_origins_list == ["http://a.com", "http://b.com"]


def test_firebase_private_key_value_is_normalized() -> None:
    settings = _settings()
    assert settings.firebase_private_key_value.splitlines() == [
        "-----BEGIN PRIVATE KEY-----",
        "abc",
        "-----END PRIVATE KEY-----",
    ]


def test_normalize_private_key_appends_trailing_newline() -> None:
    assert normalize_private_key("a\\nb").endswith("\n")
