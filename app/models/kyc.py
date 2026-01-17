import uuid
from sqlalchemy import Column, String, Enum, DateTime, func, Text
from sqlalchemy.dialects.postgresql import UUID, JSONB
from app.core.database import Base
import enum

class KYCStatus(str, enum.Enum):
    INIT = "INIT"
    ID_UPLOADED = "ID_UPLOADED"
    ID_FAILED = "ID_FAILED"
    ID_VERIFIED = "ID_VERIFIED"
    SELFIE_UPLOADED = "SELFIE_UPLOADED"
    SUCCESS = "SUCCESS"
    REJECTED = "REJECTED"

class KYCApplication(Base):
    __tablename__ = "kyc_applications"

    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    status = Column(Enum(KYCStatus), default=KYCStatus.INIT, nullable=False)
    email = Column(String, nullable=True, index=True)
    rejection_reason = Column(Text, nullable=True)
    
    # Store extracted OCR data as JSON
    ocr_data = Column(JSONB, nullable=True)
    
    # File paths
    id_image_path = Column(Text, nullable=True)
    face_image_path = Column(Text, nullable=True) # Cropped face from ID
    selfie_image_path = Column(Text, nullable=True)

    created_at = Column(DateTime(timezone=True), server_default=func.now())
    updated_at = Column(DateTime(timezone=True), onupdate=func.now(), server_default=func.now())

class KYCExtractedData(Base):
    __tablename__ = "kyc_extracted_data"

    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    application_id = Column(UUID(as_uuid=True), index=True, nullable=False) # FK handled manually or we can add ForeignKey
    
    # Extracted fields - all NOT NULL as requested
    id_karyawan = Column(String, nullable=False)
    nama_lengkap = Column(String, nullable=False)
    jabatan = Column(String, nullable=False)
    departemen = Column(String, nullable=False)
    berlaku_tanggal = Column(String, nullable=False) # Keeping as String for now to match '2028-12-31' format or similar
    
    created_at = Column(DateTime(timezone=True), server_default=func.now())
