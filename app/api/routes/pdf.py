import logging
from datetime import UTC, datetime
from pathlib import Path
from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException, status

from app.api.dependencies.auth import verify_api_key
from app.core.config import Settings, get_settings
from app.schemas.pdf import PdfGenerationRequest, PdfGenerationResponse
from app.services.pdf_generator import generate_sale_pdf

logger = logging.getLogger(__name__)

router = APIRouter(prefix="/sales")


@router.post(
    "/pdf",
    response_model=PdfGenerationResponse,
    status_code=status.HTTP_201_CREATED,
    summary="Generate PDF for a sale",
    dependencies=[Depends(verify_api_key)],
)
def create_sale_pdf(
    payload: PdfGenerationRequest,
    settings: Annotated[Settings, Depends(get_settings)],
) -> PdfGenerationResponse:
    try:
        generated_file = generate_sale_pdf(payload, Path(settings.pdf_storage_dir))
    except Exception as exc:
        logger.exception("Failed to generate PDF for sale_id=%s", payload.sale_id)
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to generate PDF",
        ) from exc

    return PdfGenerationResponse(
        sale_id=payload.sale_id,
        file_name=generated_file.name,
        file_url=settings.build_file_url(generated_file.name),
        generated_at=datetime.now(UTC),
    )