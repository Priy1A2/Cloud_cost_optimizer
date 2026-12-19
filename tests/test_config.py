import pytest

from app.config import get_settings
from app.errors import ConfigError


def test_groq_provider_selected(monkeypatch):
    monkeypatch.setenv("LLM_PROVIDER", "groq")
    monkeypatch.setenv("GROQ_API_KEY", "test-key")
    settings = get_settings()
    assert settings.provider == "groq"
    assert settings.api_key == "test-key"
    assert "groq.com" in settings.api_url


def test_unknown_provider_fails_clearly(monkeypatch):
    monkeypatch.setenv("LLM_PROVIDER", "nonsense")
    with pytest.raises(ConfigError):
        get_settings()


def test_missing_key_fails_clearly(monkeypatch):
    monkeypatch.setenv("LLM_PROVIDER", "groq")
    monkeypatch.setenv("GROQ_API_KEY", "")
    with pytest.raises(ConfigError):
        get_settings()
