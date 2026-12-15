from sqlalchemy.orm import Session

from app.models.chat import ChatSession, Message


def create_session(db: Session, user_id: int) -> ChatSession:
    chat = ChatSession(user_id=user_id)
    db.add(chat)
    db.commit()
    db.refresh(chat)
    return chat


def get_session(db: Session, session_id: int) -> ChatSession | None:
    return db.get(ChatSession, session_id)


def add_messages(db: Session, session_id: int, user_text: str, bot_text: str) -> None:
    db.add_all([
        Message(session_id=session_id, sender="user", text=user_text),
        Message(session_id=session_id, sender="bot", text=bot_text),
    ])
    db.commit()


def get_messages(db: Session, session_id: int) -> list[Message]:
    return db.query(Message).filter(Message.session_id == session_id).order_by(Message.id).all()


def delete_messages(db: Session, session_id: int) -> None:
    db.query(Message).filter(Message.session_id == session_id).delete()
    db.commit()
