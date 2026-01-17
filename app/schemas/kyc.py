from pydantic import BaseModel, ConfigDict
from enum import Enum
from typing import Optional, Dict, Any
from datetime import datetime
from uuid import UUID

class KYCStatus(str, Enum):
    INIT = "INIT"
    ID_UPLOADED = "ID_UPLOADED"
    ID_FAILED = "ID_FAILED"
    ID_VERIFIED = "ID_VERIFIED"
    SELFIE_UPLOADED = "SELFIE_UPLOADED"
    SUCCESS = "SUCCESS"
    REJECTED = "REJECTED"

class OCRData(BaseModel):
    nik: Optional[str] = None
    nama_lengkap: Optional[str] = None
    tempat_lahir: Optional[str] = None
    tanggal_lahir: Optional[str] = None
    jenis_kelamin: Optional[str] = None
    alamat: Optional[str] = None
    agama: Optional[str] = None
    status_perkawinan: Optional[str] = None
    pekerjaan: Optional[str] = None
    kewarganegaraan: Optional[str] = None
    berlaku_hingga: Optional[str] = None

class KYCApplicationBase(BaseModel):
    status: KYCStatus = KYCStatus.INIT
    rejection_reason: Optional[str] = None
    ocr_data: Optional[Dict[str, Any]] = None

class KYCApplicationCreate(BaseModel):
    email: str

class KYCApplicationResponse(KYCApplicationBase):
    id: UUID
    email: Optional[str] = None
    id_image_path: Optional[str] = None
    face_image_path: Optional[str] = None
    selfie_image_path: Optional[str] = None
    created_at: datetime
    updated_at: datetime

    model_config = ConfigDict(from_attributes=True)
