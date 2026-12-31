import pytest

from app.config import settings


@pytest.fixture(autouse=True)
def _isolate_settings_from_local_env(monkeypatch):
    """Keep a developer's .env (ADMIN_EMAIL, APP_PASSWORD, proxy settings) out of the tests."""
    monkeypatch.setattr(settings, "admin_email", "")
    monkeypatch.setattr(settings, "app_username", "")
    monkeypatch.setattr(settings, "app_password", "")
    monkeypatch.setattr(settings, "trusted_proxies", "")
    monkeypatch.setattr(settings, "session_cookie_secure", None)
