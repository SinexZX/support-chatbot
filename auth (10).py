import logging

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.core.security import create_token, hash_password, verify_password
from app.repositories.users import create_user, get_user_by_username
from app.schemas.auth import LoginData, RegisterData

router = APIRouter(prefix="/auth", tags=["Авторизация"])
logger = logging.getLogger(__name__)


@router.post("/register", status_code=status.HTTP_201_CREATED)
async def register(data: RegisterData, db: Session = Depends(get_db)):
    username = data.username.strip()
    if get_user_by_username(db, username):
        raise HTTPException(status_code=409, detail="Такой логин уже занят")

    user = create_user(db, username, hash_password(data.password))
    logger.info("Зарегистрирован пользователь: user_id=%s", user.id)
    return {"message": "Регистрация успешна", "user_id": user.id}


@router.post("/login")
async def login(data: LoginData, db: Session = Depends(get_db)):
    user = get_user_by_username(db, data.username.strip())
    if user is None or not verify_password(data.password, user.password_hash):
        logger.warning("Неудачная попытка входа для логина: %s", data.username)
        raise HTTPException(status_code=401, detail="Неверный логин или пароль")

    return {"access_token": create_token(user.id), "token_type": "bearer"}
