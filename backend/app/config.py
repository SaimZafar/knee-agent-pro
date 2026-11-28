"""Settings, read from environment variables or a .env file (see .env.example)."""
from functools import lru_cache
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", extra="ignore")

    app_name: str = "Knee MRI Evidence Agent"
    version: str = "2.0.0"
    database_url: str = "sqlite:///./knee.db"          # e.g. postgresql+psycopg://user:pass@localhost/knee
    secret_key: str = "dev-secret-change-me"
    access_token_minutes: int = 60 * 12
    cors_origins: str = "http://localhost:5173,http://localhost:8000"
    max_upload_mb: int = 200
    seed_demo: bool = True                             # create demo@knee.ai / demo1234 with one sample exam on first start

    artifacts: str = "artifacts"                       # trained models (see README); empty folder = DEMO mode
    folds_to_use: str = "0"                            # e.g. "0,1,2,3,4" for the full ensemble
    kb_dir: str = "kb"
    storage_dir: str = "storage"
    static_dir: str = "../frontend/dist"               # built frontend, served by FastAPI when present

    llm_api_key: str | None = None                     # any OpenAI-compatible chat API with tool calling
    llm_base_url: str | None = None
    llm_model: str | None = None


@lru_cache
def get_settings() -> Settings:
    return Settings()
