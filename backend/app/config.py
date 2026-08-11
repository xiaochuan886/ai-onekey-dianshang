"""Application configuration loaded from environment / .env."""

from pathlib import Path
from pydantic_settings import BaseSettings


BACKEND_DIR = Path(__file__).resolve().parent.parent
PROJECT_ROOT = BACKEND_DIR.parent


class Settings(BaseSettings):
    # Volcano Engine Ark
    ark_api_key: str = ""
    ark_base_url: str = "https://ark.cn-beijing.volces.com/api/v3"
    video_model: str = "doubao-seedance-2-0-mini-260615"
    llm_model: str = "doubao-seed-2-1-turbo-260628"
    image_model: str = "doubao-seedream-5-0-pro-260628"

    # Server
    api_host: str = "0.0.0.0"
    api_port: int = 8000

    # Worker
    worker_concurrency: int = 2
    worker_poll_interval: int = 3

    # Storage
    data_dir: str = str(BACKEND_DIR / "data")

    # Auth
    api_keys: str = "local-dev-key"

    class Config:
        env_file = str(BACKEND_DIR / ".env")
        env_file_encoding = "utf-8"

    @property
    def media_dir(self) -> Path:
        p = Path(self.data_dir) / "media"
        p.mkdir(parents=True, exist_ok=True)
        return p

    @property
    def db_path(self) -> Path:
        return Path(self.data_dir) / "onekey.db"

    @property
    def valid_api_keys(self) -> set[str]:
        return {k.strip() for k in self.api_keys.split(",") if k.strip()}


settings = Settings()
