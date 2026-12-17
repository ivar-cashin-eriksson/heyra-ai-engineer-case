import pytest


@pytest.fixture(autouse=True)
def no_paid_calls(monkeypatch):
    """Tests never reach the real API, whatever is in .env."""
    monkeypatch.setenv("ANTHROPIC_API_KEY", "not-a-real-key")
    monkeypatch.setenv("ANTHROPIC_BASE_URL", "http://127.0.0.1:9")
