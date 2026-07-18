import uuid

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.pdf import PDFDocument


class PDFRepository:
    def __init__(self, db: AsyncSession):
        self.db = db

    async def create(self, pdf: PDFDocument) -> PDFDocument:
        self.db.add(pdf)
        await self.db.commit()
        await self.db.refresh(pdf)
        return pdf

    async def get_by_id(self, pdf_id: uuid.UUID, owner_id: uuid.UUID) -> PDFDocument | None:
        result = await self.db.execute(
            select(PDFDocument).where(PDFDocument.id == pdf_id, PDFDocument.owner_id == owner_id)
        )
        return result.scalar_one_or_none()

    async def list_by_owner(self, owner_id: uuid.UUID) -> list[PDFDocument]:
        result = await self.db.execute(
            select(PDFDocument).where(PDFDocument.owner_id == owner_id).order_by(PDFDocument.created_at.desc())
        )
        return list(result.scalars().all())

    async def get_many_by_ids(self, pdf_ids: list[uuid.UUID], owner_id: uuid.UUID) -> list[PDFDocument]:
        if not pdf_ids:
            return []
        result = await self.db.execute(
            select(PDFDocument).where(PDFDocument.id.in_(pdf_ids), PDFDocument.owner_id == owner_id)
        )
        return list(result.scalars().all())

    async def update(self, pdf: PDFDocument) -> PDFDocument:
        await self.db.commit()
        await self.db.refresh(pdf)
        return pdf

    async def delete(self, pdf: PDFDocument) -> None:
        await self.db.delete(pdf)
        await self.db.commit()
