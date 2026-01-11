from datetime import datetime, timedelta, timezone

from cryptography.fernet import Fernet
from fastapi import APIRouter, Depends, HTTPException, Request, Response
from fastapi.security import OAuth2PasswordBearer, OAuth2PasswordRequestForm
from jose import JWTError, jwt
from ldap3 import Connection
from passlib.context import CryptContext
from pydantic import BaseModel
from sqlalchemy.orm import Session
from starlette import status

from ..config import (
    ACCESS_TOKEN_EXPIRE_MINUTES,
    DOMAIN_SERVER,
    JWT_HASH_ALGORITHM,
    SECRET_KEY,
    SECURED_COOKIES_ONLY,
)
from .database import SessionLocal
from .models import Users

router = APIRouter(prefix="/auth", tags=["Authentication"])

bcrypt_context = CryptContext(schemes=["bcrypt"], deprecated="auto")
oauth2_bearer = OAuth2PasswordBearer(tokenUrl="auth/login")

cipher_suite = Fernet(SECRET_KEY)


# ---------------- MODELS ---------------- #


class CreateUserRequest(BaseModel):
    username: str
    password: str
    email: str
    first_name: str
    last_name: str
    department: str | None = None
    division: str | None = None
    p_title: str | None = None
    p_level: str | None = None
    is_admin: bool = False
    timeout_flag: bool = False


class Token(BaseModel):
    access_token: str
    token_type: str


# ---------------- DB ---------------- #


def get_db():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()


# ---------------- UTILS ---------------- #


def create_access_token(username: str, user_id: int, expires_delta: timedelta):
    expire = datetime.now(tz=timezone.utc) + expires_delta

    payload = {
        "sub": username,
        "id": user_id,
        "exp": int(expire.timestamp()),  # ✅ FIX
        "timeout": int(expires_delta.total_seconds()),
    }

    return jwt.encode(payload, SECRET_KEY, algorithm=JWT_HASH_ALGORITHM)


def encrypt_token(token: str) -> str:
    return cipher_suite.encrypt(token.encode()).decode()


def decrypt_token(encrypted_token: str) -> str:
    return cipher_suite.decrypt(encrypted_token.encode()).decode()


# ---------------- AUTH DEPENDENCY ---------------- #


async def get_current_user(request: Request, db: Session = Depends(get_db)):
    encrypted_token = request.cookies.get("access_token")

    if not encrypted_token:
        raise HTTPException(status_code=401, detail="Not authenticated")

    try:
        token = decrypt_token(encrypted_token)
        payload = jwt.decode(token, SECRET_KEY, algorithms=[JWT_HASH_ALGORITHM])

        username: str = payload.get("sub")
        user_id: int = payload.get("id")
        exp: int = payload.get("exp")
        timeout: int = payload.get("timeout")

        if not username or not user_id:
            raise HTTPException(status_code=401, detail="Invalid token")

        if datetime.now(tz=timezone.utc).timestamp() > exp:
            user = db.query(Users).filter(Users.id == user_id).first()
            if user:
                user.currently_active = False
                db.commit()
            raise HTTPException(status_code=401, detail="Session expired")

        user = db.query(Users).filter(Users.username == username).first()
        if not user:
            raise HTTPException(status_code=401, detail="User not found")

        user.last_active = datetime.now()
        user.currently_active = True
        db.commit()

        return {
            "username": username,
            "id": user_id,
            "timeout": timeout,
            "first_name": user.first_name,
            "is_admin": user.is_admin,
        }

    except JWTError:
        raise HTTPException(status_code=401, detail="Invalid token")


# ---------------- ROUTES ---------------- #


@router.post("/login", response_model=Token)
async def login(
    response: Response,
    form_data: OAuth2PasswordRequestForm = Depends(),
    db: Session = Depends(get_db),
):
    # LDAP authentication
    try:
        Connection(
            server=DOMAIN_SERVER,
            user=f"revenue\\{form_data.username}",
            password=form_data.password,
            auto_bind=True,
        )
    except Exception:
        raise HTTPException(status_code=401, detail="Invalid domain credentials")

    user = db.query(Users).filter(Users.username == form_data.username).first()
    if not user:
        raise HTTPException(status_code=401, detail="User not found")

    user.login_count += 1
    user.last_active = datetime.now()
    user.currently_active = True
    db.commit()

    exp_minutes = ACCESS_TOKEN_EXPIRE_MINUTES if user.timeout_flag else 60 * 24 * 30

    token = create_access_token(
        user.username,
        user.id,
        timedelta(minutes=exp_minutes),
    )

    encrypted_token = encrypt_token(token)

    response.set_cookie(
        key="access_token",
        value=encrypted_token,
        httponly=True,
        secure=False, 
        samesite="lax",
        path="/",
        max_age=exp_minutes * 60,
    )

    return {
        "access_token": encrypted_token,
        "token_type": "bearer",
        "is_admin": user.is_admin,
        "currently_active": user.currently_active,
    }


@router.get("/check-session")
async def check_session(current_user: dict = Depends(get_current_user)):
    return {"message": "Session valid", "user": current_user}


@router.post("/logout")
async def logout(
    response: Response,
    current_user: dict = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    user = db.query(Users).filter(Users.id == current_user["id"]).first()
    if user:
        user.currently_active = False
        user.last_active = datetime.now()
        db.commit()

    response.delete_cookie("access_token")
    return {"message": "Logged out"}
