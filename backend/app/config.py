from pathlib import Path

from pydantic_settings import BaseSettings, SettingsConfigDict

INSECURE_PARENT_PINS = frozenset({"", "1234", "0000", "1111", "123456"})
INSECURE_APP_PASSWORDS = INSECURE_PARENT_PINS | frozenset({"password", "admin", "brightspark"})


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=(".env", "../.env"),
        env_file_encoding="utf-8",
        extra="ignore",
    )

    llm_base_url: str = "https://api.openai.com/v1"
    llm_api_key: str = ""
    llm_model: str = "gpt-4o-mini"
    database_url: str = "sqlite:///./data/brightspark.db"
    parent_pin: str = ""
    parent_token_ttl_seconds: int = 8 * 60 * 60
    parent_pin_max_failures: int = 5
    parent_pin_lockout_seconds: int = 15 * 60
    app_username: str = ""
    app_password: str = ""
    admin_email: str = ""
    app_session_ttl_seconds: int = 7 * 24 * 60 * 60
    app_login_max_failures: int = 5
    app_login_ip_max_failures: int = 30
    app_login_account_max_failures: int = 50
    app_login_lockout_seconds: int = 15 * 60
    trusted_proxies: str = ""
    session_cookie_secure: bool | None = None
    chat_rate_limit_per_minute: int = 20
    frontend_dist_dir: str = str(Path(__file__).resolve().parents[2] / "frontend" / "dist")

    @property
    def llm_configured(self) -> bool:
        return bool(self.llm_api_key and self.llm_api_key.strip())

    @property
    def effective_admin_email(self) -> str:
        raw = (self.admin_email or self.app_username or "").strip().lower()
        return raw or "admin@brightspark.local"

    @property
    def admin_email_configured(self) -> bool:
        return bool((self.admin_email or self.app_username or "").strip())

    @property
    def effective_app_password(self) -> str:
        return (self.app_password or "").strip() or (self.parent_pin or "").strip()

    def parent_pin_problem(self) -> str | None:
        pin = (self.parent_pin or "").strip()
        if pin in INSECURE_PARENT_PINS:
            return "PARENT_PIN is unset or uses a well-known default. Set a private PIN in .env."
        if len(pin) < 4:
            return "PARENT_PIN must be at least 4 characters."
        return None

    def app_password_problem(self) -> str | None:
        raw = (self.app_password or "").strip()
        if not raw:
            return None
        if raw.lower() in INSECURE_APP_PASSWORDS:
            return "APP_PASSWORD uses a well-known default. Choose a private password in .env."
        if len(raw) < 3:
            return "APP_PASSWORD must be at least 3 characters."
        return None

    def multi_family_problem(self) -> str | None:
        """Why this install must not host other families yet, or None if it may."""
        if not self.admin_email_configured:
            return "Set ADMIN_EMAIL in .env so the admin account has a known sign-in email."
        raw = (self.app_password or "").strip()
        if not raw or raw == (self.parent_pin or "").strip():
            return "Set APP_PASSWORD in .env to a sign-in password that differs from PARENT_PIN."
        return None


settings = Settings()
