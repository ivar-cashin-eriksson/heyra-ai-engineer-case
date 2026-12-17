import pytest


@pytest.fixture(autouse=True)
def no_paid_calls(monkeypatch):
    """Tests never reach the real API, whatever is in .env."""
    monkeypatch.setenv("LLM_ENABLED", "false")
    monkeypatch.setenv("ANTHROPIC_API_KEY", "not-a-real-key")
