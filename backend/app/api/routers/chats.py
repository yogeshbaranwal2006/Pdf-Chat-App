import uuid

from fastapi import APIRouter, Depends, Query, status
from fastapi.responses import StreamingResponse

from app.api.deps import get_chat_service, get_current_user
from app.models.user import User
from app.schemas.chat import (
    ChatCreate,
    ChatDetail,
    ChatMessageRequest,
    ChatRead,
    ChatUpdate,
    MessageRead,
)
from app.services.chat_service import ChatService

router = APIRouter(prefix="/chats", tags=["Chats"])


@router.post("", response_model=ChatRead, status_code=status.HTTP_201_CREATED)
async def create_chat(
    payload: ChatCreate,
    user: User = Depends(get_current_user),
    chat_service: ChatService = Depends(get_chat_service),
):
    return await chat_service.create_chat(user, payload)


@router.get("", response_model=list[ChatRead])
async def list_chats(
    search: str | None = Query(default=None, description="Search chat titles"),
    user: User = Depends(get_current_user),
    chat_service: ChatService = Depends(get_chat_service),
):
    return await chat_service.list_chats(user, search=search)


@router.get("/{chat_id}", response_model=ChatDetail)
async def get_chat(
    chat_id: uuid.UUID,
    user: User = Depends(get_current_user),
    chat_service: ChatService = Depends(get_chat_service),
):
    return await chat_service.get_chat(chat_id, user)


@router.patch("/{chat_id}", response_model=ChatRead)
async def update_chat(
    chat_id: uuid.UUID,
    payload: ChatUpdate,
    user: User = Depends(get_current_user),
    chat_service: ChatService = Depends(get_chat_service),
):
    return await chat_service.update_chat(chat_id, user, payload)


@router.delete("/{chat_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_chat(
    chat_id: uuid.UUID,
    user: User = Depends(get_current_user),
    chat_service: ChatService = Depends(get_chat_service),
):
    await chat_service.delete_chat(chat_id, user)
    return None


@router.post("/{chat_id}/messages", response_model=MessageRead)
async def send_message(
    chat_id: uuid.UUID,
    payload: ChatMessageRequest,
    user: User = Depends(get_current_user),
    chat_service: ChatService = Depends(get_chat_service),
):
    """Non-streaming endpoint: returns the full assistant message with source citations."""
    return await chat_service.ask_question(chat_id, user, payload.content)


@router.post("/{chat_id}/messages/stream")
async def send_message_stream(
    chat_id: uuid.UUID,
    payload: ChatMessageRequest,
    user: User = Depends(get_current_user),
    chat_service: ChatService = Depends(get_chat_service),
):
    """Server-Sent Events endpoint. Streams answer tokens, ending with a
    `[[SOURCES]]<json>` marker containing the source citations."""

    async def event_stream():
        async for token in chat_service.ask_question_stream(chat_id, user, payload.content):
            yield f"data: {token}\n\n"
        yield "event: done\ndata: {}\n\n"

    return StreamingResponse(event_stream(), media_type="text/event-stream")
