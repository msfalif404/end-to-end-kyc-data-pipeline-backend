from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.future import select
from app.models.kyc import KYCApplication, KYCStatus, KYCExtractedData
from uuid import UUID
from typing import Optional, Dict, Any

class KYCRepository:
    def __init__(self, db: AsyncSession):
        self.db = db

    async def create_application(self, email: Optional[str] = None) -> KYCApplication:
        db_obj = KYCApplication(email=email)
        self.db.add(db_obj)
        await self.db.commit()
        await self.db.refresh(db_obj)
        return db_obj

    async def get_application(self, application_id: UUID) -> Optional[KYCApplication]:
        result = await self.db.execute(select(KYCApplication).filter(KYCApplication.id == application_id))
        return result.scalars().first()

    async def get_active_application_by_email(self, email: str) -> Optional[KYCApplication]:
        # Find latest session for this email that is NOT in a terminal state (SUCCESS/REJECTED)
        # Actually, user might want to resume even if rejected? Let's say only if not terminal for now to avoid locking them out.
        # But user said "every time i start new... data still inserted". They want to resume 'incomplete' ones.
        query = select(KYCApplication).filter(
            KYCApplication.email == email,
            KYCApplication.status.notin_([KYCStatus.SUCCESS, KYCStatus.REJECTED])
        ).order_by(KYCApplication.created_at.desc())
        
        result = await self.db.execute(query)
        return result.scalars().first()

    async def update_status(self, application_id: UUID, status: KYCStatus, rejection_reason: Optional[str] = None) -> Optional[KYCApplication]:
        app = await self.get_application(application_id)
        if app:
            app.status = status
            if rejection_reason:
                app.rejection_reason = rejection_reason
            await self.db.commit()
            await self.db.refresh(app)
        return app

    async def update_id_data(self, application_id: UUID, id_image_path: str, ocr_data: Dict[str, Any], face_image_path: Optional[str] = None) -> Optional[KYCApplication]:
        app = await self.get_application(application_id)
        if app:
            app.id_image_path = id_image_path
            app.ocr_data = ocr_data
            
            # Save to KYCExtractedData table
            # Check if exists
            result = await self.db.execute(select(KYCExtractedData).filter(KYCExtractedData.application_id == application_id))
            extracted_record = result.scalars().first()
            
            if not extracted_record:
                extracted_record = KYCExtractedData(application_id=application_id)
                self.db.add(extracted_record)
            
            # Update fields
            extracted_record.id_karyawan = ocr_data.get('id_karyawan', 'UNKNOWN')
            extracted_record.nama_lengkap = ocr_data.get('nama_lengkap', 'UNKNOWN')
            extracted_record.jabatan = ocr_data.get('jabatan', 'UNKNOWN')
            extracted_record.departemen = ocr_data.get('departemen', 'UNKNOWN')
            extracted_record.berlaku_tanggal = ocr_data.get('berlaku_tanggal', 'UNKNOWN')

            if face_image_path:
                app.face_image_path = face_image_path
            await self.db.commit()
            await self.db.refresh(app)
        return app
    
    async def update_selfie(self, application_id: UUID, selfie_image_path: str) -> Optional[KYCApplication]:
        app = await self.get_application(application_id)
        if app:
            app.selfie_image_path = selfie_image_path
            await self.db.commit()
            await self.db.refresh(app)
        return app
