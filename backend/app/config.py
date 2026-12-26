"""Settings, read from the environment or backend/.env. No secret is ever written here."""
from functools import lru_cache

from pydantic_settings import BaseSettings, SettingsConfigDict

LIVE = "https://enterprise-docsearch-abdullah.vercel.app"


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", env_file_encoding="utf-8", extra="ignore")

    groq_api_key: str = ""  # Without it the app still finds passages, it just doesn't write an answer.
    answer_model: str = "openai/gpt-oss-20b"

    pinecone_api_key: str = ""  # Without it passages are kept in memory, which is enough to run and test the app.
    pinecone_index_name: str = ""

    port: int = 8000
    allowed_origins: str = "http://localhost:5173,http://localhost:4173"

    max_file_mb: int = 10
    max_passages: int = 1000
    keep_hours: int = 24

    def origins(self) -> list[str]:
        # The live page is always allowed, so a forgotten setting on the host can't switch the search off.
        return [LIVE, *(o.strip().rstrip("/") for o in self.allowed_origins.split(",") if o.strip() not in ("", "*"))]


@lru_cache
def get_settings() -> Settings:
    return Settings()
