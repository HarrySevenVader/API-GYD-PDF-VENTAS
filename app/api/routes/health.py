from fastapi import APIRouter, Response

router = APIRouter()


@router.get("/health", summary="Health check")
def health() -> dict[str, str]:
    return {"status": "ok", "service": "api-pdf-gyd"}


@router.head("/health", include_in_schema=False)
def health_head() -> Response:
    return Response(status_code=200)