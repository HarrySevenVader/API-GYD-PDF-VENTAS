import pytest
from fastapi.testclient import TestClient

from app.core.config import get_settings
from app.main import create_app


@pytest.fixture(autouse=True)
def test_environment(monkeypatch: pytest.MonkeyPatch, tmp_path: str) -> None:
    monkeypatch.setenv("APP_API_KEY", "test-api-key")
    monkeypatch.setenv("APP_BASE_URL", "http://testserver")
    monkeypatch.setenv("PDF_STORAGE_DIR", str(tmp_path))
    monkeypatch.setenv("PDF_PUBLIC_PATH", "/files")
    get_settings.cache_clear()
    yield
    get_settings.cache_clear()


@pytest.fixture
def client() -> TestClient:
    return TestClient(create_app())