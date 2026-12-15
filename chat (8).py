import logging

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session

from app.api.deps import get_current_user
from app.core.database import get_db
from app.models.user import User
from app.repositories.chats import (
    add_messages, create_session, delete_messages, get_messages, get_session
)
from app.schemas.chat import MessageData
from app.services.bot import get_answer

router = APIRouter(prefix="/chat", tags=["Чат"])
logger = logging.getLogger(__name__)


def get_owned_session(db: Session, session_id: int, user_id: int):
    chat = get_session(db, session_id)
    if chat is None or chat.user_id != user_id:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Сессия не найдена",
        )
    return chat


@router.post("/session")
async def new_session(
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    chat = create_session(db, user.id)
    logger.info("Создана сессия чата: user_id=%s, session_id=%s", user.id, chat.id)
    return {"session_id": chat.id}


@router.post("/message")
async def send_message(
    data: MessageData,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    chat = get_owned_session(db, data.session_id, user.id)
    answer = get_answer(data.text)
    add_messages(db, chat.id, data.text, answer)
    logger.info("Сообщение сохранено: user_id=%s, session_id=%s", user.id, chat.id)
    return {"answer": answer}


@router.get("/history/{session_id}")
async def history(
    session_id: int,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    get_owned_session(db, session_id, user.id)
    return [
        {
            "id": item.id,
            "sender": item.sender,
            "text": item.text,
            "created_at": item.created_at.isoformat() if item.created_at else None,
        }
        for item in get_messages(db, session_id)
    ]


@router.delete("/history/{session_id}")
async def clear_history(
    session_id: int,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    get_owned_session(db, session_id, user.id)
    delete_messages(db, session_id)
    logger.info("История очищена: user_id=%s, session_id=%s", user.id, session_id)
    return {"message": "История очищена"}
