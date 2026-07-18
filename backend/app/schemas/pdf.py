import uuid
from datetime import datetime

from pydantic import BaseModel, ConfigDict, Field

from app.models.pdf import PDFStatus


class PDFRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    display_name: str
    page_count: int
    status: PDFStatus
    created_at: datetime


class PDFRename(BaseModel):
    display_name: str = Field(min_length=1, max_length=255)


class PDFUploadResponse(BaseModel):
    pdf: PDFRead
    message: str
