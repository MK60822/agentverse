from functools import lru_cache
import os
from pathlib import Path

from dotenv import load_dotenv
from pydantic import BaseModel, Field


BASE_DIR: Path = Path(__file__).resolve().parent
load_dotenv(BASE_DIR / ".env")


def project_path_from_env(name: str, default: Path) -> Path:
    configured = Path(os.getenv(name, str(default)))
    return configured if configured.is_absolute() else BASE_DIR / configured


class Settings(BaseModel):
    """Application settings loaded from environment variables."""

    app_name: str = Field(default_factory=lambda: os.getenv("APP_NAME", "Universal Bureaucracy Agent"))
    environment: str = Field(default_factory=lambda: os.getenv("ENVIRONMENT", "development"))
    openai_api_key: str | None = Field(default_factory=lambda: os.getenv("OPENAI_API_KEY") or None)
    openai_model: str = Field(default_factory=lambda: os.getenv("OPENAI_MODEL", "gpt-4.1-mini"))
    embedding_model: str = Field(default_factory=lambda: os.getenv("OPENAI_EMBEDDING_MODEL", "text-embedding-3-small"))
    database_path: Path = Field(default_factory=lambda: project_path_from_env("DATABASE_PATH", BASE_DIR / "database" / "memory.db"))
    upload_dir: Path = Field(default_factory=lambda: project_path_from_env("UPLOAD_DIR", BASE_DIR / "uploads"))
    output_dir: Path = Field(default_factory=lambda: project_path_from_env("OUTPUT_DIR", BASE_DIR / "outputs"))
    data_dir: Path = Field(default_factory=lambda: project_path_from_env("DATA_DIR", BASE_DIR / "data"))
    vectorstore_dir: Path = Field(default_factory=lambda: project_path_from_env("VECTORSTORE_DIR", BASE_DIR / "vectorstore"))
    log_level: str = Field(default_factory=lambda: os.getenv("LOG_LEVEL", "INFO"))

    def ensure_directories(self) -> None:
        for path in [
            self.database_path.parent,
            self.upload_dir,
            self.output_dir,
            self.data_dir,
            self.vectorstore_dir,
        ]:
            path.mkdir(parents=True, exist_ok=True)


@lru_cache
def get_settings() -> Settings:
    settings = Settings()
    settings.ensure_directories()
    return settings
