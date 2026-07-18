import uuid

from fastapi import APIRouter, Depends, File, UploadFile, status

from app.api.deps import get_current_user, get_pdf_service
from app.models.user import User
from app.schemas.pdf import PDFRead, PDFRename, PDFUploadResponse
from app.services.pdf_service import PDFService

router = APIRouter(prefix="/pdfs", tags=["PDFs"])


@router.post("", response_model=PDFUploadResponse, status_code=status.HTTP_201_CREATED)
async def upload_pdf(
    file: UploadFile = File(...),
    user: User = Depends(get_current_user),
    pdf_service: PDFService = Depends(get_pdf_service),
):
    pdf = await pdf_service.upload_pdf(file, user)
    return PDFUploadResponse(pdf=PDFRead.model_validate(pdf), message="PDF uploaded and processed successfully")


@router.get("", response_model=list[PDFRead])
async def list_pdfs(
    user: User = Depends(get_current_user),
    pdf_service: PDFService = Depends(get_pdf_service),
):
    return await pdf_service.list_pdfs(user)


@router.patch("/{pdf_id}", response_model=PDFRead)
async def rename_pdf(
    pdf_id: uuid.UUID,
    payload: PDFRename,
    user: User = Depends(get_current_user),
    pdf_service: PDFService = Depends(get_pdf_service),
):
    return await pdf_service.rename_pdf(pdf_id, user, payload)


@router.delete("/{pdf_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_pdf(
    pdf_id: uuid.UUID,
    user: User = Depends(get_current_user),
    pdf_service: PDFService = Depends(get_pdf_service),
):
    await pdf_service.delete_pdf(pdf_id, user)
    return None
