import hashlib
import logging
import uuid
from pathlib import Path

from fastapi import HTTPException, UploadFile, status

from app.core.config import settings
from app.models.pdf import PDFDocument, PDFStatus
from app.models.user import User
from app.repositories.pdf_repository import PDFRepository
from app.schemas.pdf import PDFRename
from app.services.rag_service import RAGService

logger = logging.getLogger(__name__)

ALLOWED_CONTENT_TYPE = "application/pdf"
MAX_UPLOAD_BYTES = settings.MAX_UPLOAD_SIZE_MB * 1024 * 1024


class PDFService:
    def __init__(self, pdf_repo: PDFRepository, rag_service: RAGService):
        self.pdf_repo = pdf_repo
        self.rag_service = rag_service

    async def upload_pdf(self, file: UploadFile, owner: User) -> PDFDocument:
        if file.content_type != ALLOWED_CONTENT_TYPE:
            raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Only PDF files are allowed")

        contents = await file.read()
        if len(contents) > MAX_UPLOAD_BYTES:
            raise HTTPException(
                status_code=status.HTTP_413_REQUEST_ENTITY_TOO_LARGE,
                detail=f"File exceeds the {settings.MAX_UPLOAD_SIZE_MB}MB limit",
            )
        if not contents.startswith(b"%PDF"):
            raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="File is not a valid PDF")

        upload_dir = Path(settings.UPLOAD_DIR) / str(owner.id)
        upload_dir.mkdir(parents=True, exist_ok=True)

        pdf_id = uuid.uuid4()
        stored_filename = f"{pdf_id}.pdf"
        file_path = upload_dir / stored_filename
        file_path.write_bytes(contents)

        # Create a short collection name (max 63 chars) by hashing user_id and pdf_id
        # Format: pdf_<first 8 chars of hash>
        hash_input = f"{owner.id}_{pdf_id}"
        hash_digest = hashlib.sha256(hash_input.encode()).hexdigest()[:16]
        collection_name = f"pdf_{hash_digest}"

        pdf = PDFDocument(
            id=pdf_id,
            owner_id=owner.id,
            filename=stored_filename,
            display_name=file.filename or stored_filename,
            file_path=str(file_path),
            collection_name=collection_name,
            status=PDFStatus.PROCESSING,
        )
        pdf = await self.pdf_repo.create(pdf)

        try:
            page_count = self.rag_service.ingest_pdf(str(file_path), collection_name)
            pdf.page_count = page_count
            pdf.status = PDFStatus.READY
        except Exception:
            logger.exception("Failed to ingest PDF %s", pdf_id)
            pdf.status = PDFStatus.FAILED

        return await self.pdf_repo.update(pdf)

    async def list_pdfs(self, owner: User) -> list[PDFDocument]:
        return await self.pdf_repo.list_by_owner(owner.id)

    async def rename_pdf(self, pdf_id: uuid.UUID, owner: User, payload: PDFRename) -> PDFDocument:
        pdf = await self._get_owned_pdf(pdf_id, owner)
        pdf.display_name = payload.display_name
        return await self.pdf_repo.update(pdf)

    async def delete_pdf(self, pdf_id: uuid.UUID, owner: User) -> None:
        pdf = await self._get_owned_pdf(pdf_id, owner)
        self.rag_service.delete_collection(pdf.collection_name)
        file_path = Path(pdf.file_path)
        if file_path.exists():
            file_path.unlink()
        await self.pdf_repo.delete(pdf)

    async def _get_owned_pdf(self, pdf_id: uuid.UUID, owner: User) -> PDFDocument:
        pdf = await self.pdf_repo.get_by_id(pdf_id, owner.id)
        if not pdf:
            raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="PDF not found")
        return pdf
