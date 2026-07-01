from functools import lru_cache
from pathlib import Path

from pydantic_settings import BaseSettings, SettingsConfigDict

ROOT_DIR = Path(__file__).resolve().parent.parent
DEFAULT_CATALOG = ROOT_DIR / "data" / "catalog_clean.json"


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=str(ROOT_DIR / ".env"),
        extra="ignore",
    )

    catalog_path: Path = DEFAULT_CATALOG
    groq_api_key: str = ""
    groq_model: str = "llama-3.3-70b-versatile"
    gemini_api_key: str = ""
    gemini_model: str = "gemini-flash-latest"
    llm_provider: str = "gemini"  # auto | groq | gemini | none
    max_recommendations: int = 10
    retrieval_top_k: int = 25
    max_context_items: int = 18


@lru_cache
def get_settings() -> Settings:
    return Settings()
