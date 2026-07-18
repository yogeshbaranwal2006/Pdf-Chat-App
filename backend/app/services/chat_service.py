import logging
import uuid
from typing import AsyncGenerator

from fastapi import HTTPException, status

from app.models.chat import Chat
from app.models.message import Message, MessageRole
from app.models.user import User
from app.repositories.chat_repository import ChatRepository
from app.repositories.message_repository import MessageRepository
from app.repositories.pdf_repository import PDFRepository
from app.schemas.chat import ChatCreate, ChatUpdate, SourceCitation
from app.services.rag_service import RAGService

logger = logging.getLogger(__name__)
TOP_K_CHUNKS = 5


class ChatService:
    def __init__(
        self,
        chat_repo: ChatRepository,
        message_repo: MessageRepository,
        pdf_repo: PDFRepository,
        rag_service: RAGService,
    ):
        self.chat_repo = chat_repo
        self.message_repo = message_repo
        self.pdf_repo = pdf_repo
        self.rag_service = rag_service

    async def create_chat(self, owner: User, payload: ChatCreate) -> Chat:
        chat = Chat(
            owner_id=owner.id,
            title=payload.title or "New Chat",
            pdf_ids=[str(pid) for pid in payload.pdf_ids],
        )
        return await self.chat_repo.create(chat)

    async def list_chats(self, owner: User, search: str | None = None) -> list[Chat]:
        return await self.chat_repo.list_by_owner(owner.id, search=search)

    async def get_chat(self, chat_id: uuid.UUID, owner: User) -> Chat:
        chat = await self.chat_repo.get_by_id(chat_id, owner.id, with_messages=True)
        if not chat:
            raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Chat not found")
        return chat

    async def update_chat(self, chat_id: uuid.UUID, owner: User, payload: ChatUpdate) -> Chat:
        chat = await self.get_chat(chat_id, owner)
        logger.info(f"Updating chat {chat_id}: title={payload.title}, pdf_ids={payload.pdf_ids}")
        if payload.title is not None:
            chat.title = payload.title
        if payload.pdf_ids is not None:
            chat.pdf_ids = [str(pid) for pid in payload.pdf_ids]
        return await self.chat_repo.update(chat)

    async def delete_chat(self, chat_id: uuid.UUID, owner: User) -> None:
        chat = await self.get_chat(chat_id, owner)
        await self.chat_repo.delete(chat)

    async def _prepare_retrieval_context(self, chat: Chat, owner: User):
        if not chat.pdf_ids:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="This chat has no PDFs attached. Attach at least one PDF to ask questions.",
            )

        pdf_uuids = [uuid.UUID(pid) for pid in chat.pdf_ids]
        pdfs = await self.pdf_repo.get_many_by_ids(pdf_uuids, owner.id)
        if not pdfs:
            raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Attached PDFs could not be found")

        collection_names = [p.collection_name for p in pdfs]
        pdf_id_by_collection = {p.collection_name: (str(p.id), p.display_name) for p in pdfs}
        return collection_names, pdf_id_by_collection

    async def _save_user_message(self, chat: Chat, content: str) -> Message:
        message = Message(chat_id=chat.id, role=MessageRole.USER, content=content)
        return await self.message_repo.create(message)

    async def ask_question(self, chat_id: uuid.UUID, owner: User, question: str) -> Message:
        """Non-streaming path: returns the full assistant Message with sources."""
        chat = await self.get_chat(chat_id, owner)
        collection_names, pdf_id_by_collection = await self._prepare_retrieval_context(chat, owner)

        await self._save_user_message(chat, question)

        history = [{"role": m.role.value, "content": m.content} for m in chat.messages]
        retrieved = self.rag_service.retrieve(question, collection_names, pdf_id_by_collection, top_k=TOP_K_CHUNKS)
        answer = await self.rag_service.generate_answer(question, retrieved, history)

        sources = [
            SourceCitation(pdf_id=c.pdf_id, pdf_name=c.pdf_name, page=c.page, snippet=c.text[:200]).model_dump()
            for c in retrieved
        ]
        assistant_message = Message(chat_id=chat.id, role=MessageRole.ASSISTANT, content=answer, sources=sources)
        assistant_message = await self.message_repo.create(assistant_message)

        if chat.title == "New Chat":
            chat.title = question[:60]
            await self.chat_repo.update(chat)

        return assistant_message

    async def ask_question_stream(
        self, chat_id: uuid.UUID, owner: User, question: str
    ) -> AsyncGenerator[str, None]:
        """Streaming path: yields answer text chunks, then persists the final message + sources."""
        chat = await self.get_chat(chat_id, owner)
        collection_names, pdf_id_by_collection = await self._prepare_retrieval_context(chat, owner)

        await self._save_user_message(chat, question)

        history = [{"role": m.role.value, "content": m.content} for m in chat.messages]
        retrieved = self.rag_service.retrieve(question, collection_names, pdf_id_by_collection, top_k=TOP_K_CHUNKS)

        full_answer = ""
        async for token in self.rag_service.generate_answer_stream(question, retrieved, history):
            full_answer += token
            yield token

        sources = [
            SourceCitation(pdf_id=c.pdf_id, pdf_name=c.pdf_name, page=c.page, snippet=c.text[:200]).model_dump()
            for c in retrieved
        ]
        assistant_message = Message(
            chat_id=chat.id, role=MessageRole.ASSISTANT, content=full_answer, sources=sources
        )
        await self.message_repo.create(assistant_message)

        if chat.title == "New Chat":
            chat.title = question[:60]
            await self.chat_repo.update(chat)

        import json

        yield f"\n[[SOURCES]]{json.dumps(sources)}"
