from functools import lru_cache

from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    app_name: str = "API PDF GYD"
    app_env: str = "development"
    app_host: str = "127.0.0.1"
    app_port: int = 8000
    app_base_url: str = "http://127.0.0.1:8000"
    app_api_key: str = "local-dev-key"
    pdf_storage_dir: str = "storage/pdfs"
    pdf_public_path: str = "/files"
    log_level: str = "info"

    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        case_sensitive=False,
        extra="ignore",
    )

    @property
    def normalized_base_url(self) -> str:
        return self.app_base_url.rstrip("/")

    @property
    def normalized_pdf_public_path(self) -> str:
        return "/" + self.pdf_public_path.strip("/")

    def build_file_url(self, file_name: str) -> str:
        sanitized_name = file_name.lstrip("/")
        return f"{self.normalized_base_url}{self.normalized_pdf_public_path}/{sanitized_name}"


@lru_cache
def get_settings() -> Settings:
    return Settings()