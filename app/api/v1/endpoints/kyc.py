import uuid
from fastapi import APIRouter, Depends, UploadFile, File, HTTPException, status
from sqlalchemy.ext.asyncio import AsyncSession
from typing import Any

from app.core.database import get_db
from app.services.kyc_workflow_service import KYCWorkflowService
from app.schemas.kyc import KYCApplicationResponse, KYCApplicationCreate

router = APIRouter()

@router.post("/init", response_model=KYCApplicationResponse)
async def init_kyc_session(
    item: KYCApplicationCreate,
    db: AsyncSession = Depends(get_db)
) -> Any:
    """
    Initialize a new KYC session or resume existing one based on email.
    """
    service = KYCWorkflowService(db)
    return await service.init_session(email=item.email)

@router.post("/{session_id}/id-card", response_model=Any)
async def upload_id_card(
    session_id: uuid.UUID,
    file: UploadFile = File(...),
    db: AsyncSession = Depends(get_db)
) -> Any:
    """
    Upload ID Card. Checks for Blur/Flip, Extracts OCR, Detects Face.
    """
    service = KYCWorkflowService(db)
    try:
        ocr_result = await service.process_id_card(session_id, file)
        return {"status": "ID_VERIFIED", "ocr_data": ocr_result}
    except ValueError as e:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=str(e),
        )
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=str(e),
        )

@router.post("/{session_id}/selfie", response_model=Any)
async def upload_selfie(
    session_id: uuid.UUID,
    file: UploadFile = File(...),
    db: AsyncSession = Depends(get_db)
) -> Any:
    """
    Upload Selfie. Verifies against ID Card face.
    """
    service = KYCWorkflowService(db)
    try:
        result = await service.process_selfie(session_id, file)
        return result
    except ValueError as e:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=str(e),
        )
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=str(e),
        )

@router.get("/{session_id}/status", response_model=KYCApplicationResponse)
async def get_kyc_status(
    session_id: uuid.UUID,
    db: AsyncSession = Depends(get_db)
) -> Any:
    """
    Get current KYC application status.
    """
    service = KYCWorkflowService(db)
    app = await service.repo.get_application(session_id)
    if not app:
        raise HTTPException(status_code=404, detail="Session not found")
    return app
