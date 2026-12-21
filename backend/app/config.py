from pathlib import Path

from pydantic_settings import BaseSettings, SettingsConfigDict

INSECURE_PARENT_PINS = frozenset({"", "1234", "0000", "1111", "123456"})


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
    chat_rate_limit_per_minute: int = 20
    frontend_dist_dir: str = str(Path(__file__).resolve().parents[2] / "frontend" / "dist")

    @property
    def llm_configured(self) -> bool:
        return bool(self.llm_api_key and self.llm_api_key.strip())

    def parent_pin_problem(self) -> str | None:
        pin = (self.parent_pin or "").strip()
        if pin in INSECURE_PARENT_PINS:
            return "PARENT_PIN is unset or uses a well-known default. Set a private PIN in .env."
        if len(pin) < 4:
            return "PARENT_PIN must be at least 4 characters."
        return None


settings = Settings()
