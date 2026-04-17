from fastapi import APIRouter

from app.api.routes.health import router as health_router
from app.api.routes.pdf import router as pdf_router

api_router = APIRouter(prefix="/api/v1")
api_router.include_router(health_router, tags=["health"])
api_router.include_router(pdf_router, tags=["sales"])