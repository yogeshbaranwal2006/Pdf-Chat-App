import uuid

from sqlalchemy import or_, select
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

from app.models.chat import Chat


class ChatRepository:
    def __init__(self, db: AsyncSession):
        self.db = db

    async def create(self, chat: Chat) -> Chat:
        self.db.add(chat)
        await self.db.commit()
        await self.db.refresh(chat)
        return chat

    async def get_by_id(self, chat_id: uuid.UUID, owner_id: uuid.UUID, with_messages: bool = False) -> Chat | None:
        stmt = select(Chat).where(Chat.id == chat_id, Chat.owner_id == owner_id)
        if with_messages:
            stmt = stmt.options(selectinload(Chat.messages))
        result = await self.db.execute(stmt)
        return result.scalar_one_or_none()

    async def list_by_owner(self, owner_id: uuid.UUID, search: str | None = None) -> list[Chat]:
        stmt = select(Chat).where(Chat.owner_id == owner_id)
        if search:
            stmt = stmt.where(Chat.title.ilike(f"%{search}%"))
        stmt = stmt.order_by(Chat.updated_at.desc())
        result = await self.db.execute(stmt)
        return list(result.scalars().all())

    async def update(self, chat: Chat) -> Chat:
        await self.db.commit()
        await self.db.refresh(chat)
        return chat

    async def delete(self, chat: Chat) -> None:
        await self.db.delete(chat)
        await self.db.commit()
