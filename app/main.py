from pathlib import Path

from fastapi import FastAPI, Response
from fastapi.staticfiles import StaticFiles

from app.api.router import api_router
from app.core.config import get_settings
from app.core.logging import configure_logging


def create_app() -> FastAPI:
    settings = get_settings()
    configure_logging(settings.log_level)
    Path(settings.pdf_storage_dir).mkdir(parents=True, exist_ok=True)

    application = FastAPI(
        title=settings.app_name,
        version="0.1.0",
        docs_url="/docs",
        redoc_url="/redoc",
    )

    application.mount(
        settings.normalized_pdf_public_path,
        StaticFiles(directory=settings.pdf_storage_dir),
        name="pdf-files",
    )
    application.include_router(api_router)

    @application.get("/", include_in_schema=False)
    def root() -> dict[str, str]:
        return {
            "message": f"{settings.app_name} running",
            "docs": "/docs",
            "health": "/api/v1/health",
        }

    @application.head("/", include_in_schema=False)
    def root_head() -> Response:
        return Response(status_code=200)

    return application


app = create_app()