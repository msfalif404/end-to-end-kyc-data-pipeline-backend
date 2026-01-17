import logging
import os
import uuid
from typing import Optional, Dict
from sqlalchemy.ext.asyncio import AsyncSession
from fastapi import UploadFile

from app.repositories.kyc_repository import KYCRepository
from app.models.kyc import KYCStatus
from app.services.risk_service import RiskService
from app.services.ocr_service import OCRService
from app.services.face_service import FaceService

logger = logging.getLogger(__name__)

UPLOAD_DIR = "uploads"
os.makedirs(UPLOAD_DIR, exist_ok=True)

class KYCWorkflowService:
    def __init__(self, db_session: AsyncSession):
        self.repo = KYCRepository(db_session)
        self.risk_service = RiskService()
        self.ocr_service = OCRService()
        self.face_service = FaceService()

    async def init_session(self, email: Optional[str] = None):
        if email:
            existing_app = await self.repo.get_active_application_by_email(email)
            if existing_app:
                return existing_app
        return await self.repo.create_application(email)

    async def process_id_card(self, session_id: uuid.UUID, file: UploadFile):
        # 1. Retrieve Application
        app = await self.repo.get_application(session_id)
        if not app:
            raise ValueError("Session not found")
        
        # 2. Save File
        file_ext = file.filename.split('.')[-1]
        file_path = os.path.join(UPLOAD_DIR, f"{session_id}_id.{file_ext}")
        with open(file_path, "wb") as buffer:
            content = await file.read()
            buffer.write(content)
            
        # 3. Quality Checks
        if self.risk_service.is_blurry(file_path):
            await self.repo.update_status(session_id, KYCStatus.ID_FAILED, "Image is blurry")
            raise ValueError("ID Card is blurry. Please upload a clear image.")
            


        # 4. OCR Extraction
        ocr_data = self.ocr_service.extract_data(file_path)
        
        # 5. Face Detection & Cropping from ID
        face_output_path = os.path.join(UPLOAD_DIR, f"{session_id}_face_crop.jpg")
        cropped_face = self.face_service.detect_and_crop(file_path, face_output_path)
        
        if not cropped_face:
            await self.repo.update_status(session_id, KYCStatus.ID_FAILED, "Face not detected on ID Card")
            raise ValueError("Could not detect face on ID Card.")

        # 6. Update DB
        await self.repo.update_id_data(session_id, file_path, ocr_data, cropped_face)
        await self.repo.update_status(session_id, KYCStatus.ID_VERIFIED)
        
        return ocr_data

    async def process_selfie(self, session_id: uuid.UUID, file: UploadFile):
        # 1. Retrieve Application
        app = await self.repo.get_application(session_id)
        if not app:
             raise ValueError("Session not found")
             
        if not app.face_image_path:
             raise ValueError("ID Card face not available. Upload ID first.")

        # 2. Save File
        file_ext = file.filename.split('.')[-1]
        file_path = os.path.join(UPLOAD_DIR, f"{session_id}_selfie.{file_ext}")
        with open(file_path, "wb") as buffer:
            content = await file.read()
            buffer.write(content)

        await self.repo.update_selfie(session_id, file_path)
        await self.repo.update_status(session_id, KYCStatus.SELFIE_UPLOADED)

        # 3. Face Verification
        try:
            verify_result = self.face_service.verify_faces(app.face_image_path, file_path)
            
            # Calculate simple similarity percentage
            # DeepFace distance represents dissimilarity. 
            # Assuming distance is roughly 0 to 1+ (ArcFace threshold usually around 0.68)
            # A simple approximation: similarity = (1 - distance) if cosine, or just use distance relative to threshold
            # Let's map it: 0 distance = 100%, threshold distance ~ 50%? or just (1-distance)*100
            # For simplicity and UI feedback:
            distance = verify_result.get('distance', 1.0)
            verified = verify_result.get('verified', False)
            
            # Clamp between 0 and 1
            similarity_ratio = max(0.0, min(1.0, 1.0 - distance))
            similarity_percent = round(similarity_ratio * 100, 1)

            if verified:
                await self.repo.update_status(session_id, KYCStatus.SUCCESS)
                return {
                    "status": "SUCCESS", 
                    "message": "KYC Verified",
                    "similarity": similarity_percent
                }
            else:
                await self.repo.update_status(session_id, KYCStatus.REJECTED, "Face not matching")
                return {
                    "status": "REJECTED", 
                    "message": f"Face verification failed (Match: {similarity_percent}%)",
                    "similarity": similarity_percent
                }
                
        except Exception as e:
             logger.error(f"Verification error: {e}")
             await self.repo.update_status(session_id, KYCStatus.ID_FAILED, f"System Error: {str(e)}")
             raise ValueError("An error occurred during verification.")
