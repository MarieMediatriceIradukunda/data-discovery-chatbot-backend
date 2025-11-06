from datetime import datetime, timedelta

from cryptography.fernet import Fernet
from fastapi import APIRouter, Depends, HTTPException, Request, Response
from fastapi.security import OAuth2PasswordBearer, OAuth2PasswordRequestForm
from jose import JWTError, jwt
from ldap3 import Connection
from passlib.context import CryptContext
from pydantic import BaseModel
from sqlalchemy.orm import Session
from starlette import status


from ..config import SECRET_KEY, ACCESS_TOKEN_EXPIRE_MINUTES, JWT_HASH_ALGORITHM, DOMAIN_SERVER, SECURED_COOKIES_ONLY
from .database import SessionLocal
from .models import Users

router = APIRouter(prefix="/auth", tags=["Authentication"])
bcrypt_context = CryptContext(schemes=["bcrypt"], deprecated="auto")
oauth2_bearer = OAuth2PasswordBearer(tokenUrl="auth/login")
cipher_suite = Fernet(SECRET_KEY)

# config = Config()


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


def get_db():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()


db_dependency = Depends(get_db)


def authenticate_user(username: str, password: str, db: Session):
    user = db.query(Users).filter(Users.username == username).first()
    if not user or not bcrypt_context.verify(password, user.hashed_password):
        return False
    return user


def create_access_token(username: str, user_id: int, expires_delta: timedelta):
    encode = {"sub": username, "id": user_id}
    expires = datetime.now() + expires_delta
    encode.update(
        {"exp": expires, "timeout": ACCESS_TOKEN_EXPIRE_MINUTES * 60 * 1000}
    )
    return jwt.encode(encode, SECRET_KEY, algorithm=JWT_HASH_ALGORITHM)


def encrypt_token(token: str) -> str:
    return cipher_suite.encrypt(token.encode()).decode()


def decrypt_token(encrypted_token: str) -> str:
    return cipher_suite.decrypt(encrypted_token.encode()).decode()


async def get_current_user(request: Request, db: Session = db_dependency):
    try:
        encrypted_token = request.cookies.get("access_token")
        if not encrypted_token:
            raise HTTPException(
                status_code=status.HTTP_401_UNAUTHORIZED,
                detail="Not authenticated.",
            )

        token = decrypt_token(encrypted_token)
        payload = jwt.decode(
            token, SECRET_KEY, algorithms=[JWT_HASH_ALGORITHM]
        )
        username: str = payload.get("sub")
        user_id: int = payload.get("id")
        exp: int = payload.get("exp")
        timeout: int = payload.get("timeout")

        if username is None or user_id is None:
            raise HTTPException(
                status_code=status.HTTP_401_UNAUTHORIZED,
                detail="Could not validate user.",
            )
        user = db.query(Users).filter(Users.username == username).first()
        if user is None:
            raise HTTPException(
                status_code=status.HTTP_401_UNAUTHORIZED,
                detail="User not found in database.",
            )
        if exp and datetime.now().timestamp() > exp:
            user.currently_active = False
            db.commit()
            raise HTTPException(
                status_code=status.HTTP_401_UNAUTHORIZED,
                detail="Session has expired. Please login again.",
            )
        user.last_active = datetime.now()
        user.currently_active = True
        db.commit()
        return {"username": username, "id": user_id, "timeout": timeout}

    except JWTError:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid or expired token.",
        )


@router.post("/", status_code=status.HTTP_201_CREATED)
async def create_user(
    create_user_request: CreateUserRequest, db: Session = db_dependency
):
    user = (
        db.query(Users).filter(Users.username == create_user_request.username).first()
    )
    if user:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Username already exists.",
        )
    create_user_model = Users(
        username=create_user_request.username,
        email=create_user_request.email,
        hashed_password=bcrypt_context.hash(create_user_request.password),
        first_name=create_user_request.first_name,
        last_name=create_user_request.last_name,
        department=create_user_request.department,
        division=create_user_request.division,
        p_title=create_user_request.p_title,
        p_level=create_user_request.p_level,
        is_admin=create_user_request.is_admin,
        registration_date=datetime.now(),
        login_count=0,
        timeout_flag=create_user_request.timeout_flag,
        currently_active=False,
        last_active=None,
    )
    db.add(create_user_model)
    db.commit()
    return {"message": "User created successfully"}


@router.post("/login", response_model=Token)
async def login(
    response: Response,
    form_data: OAuth2PasswordRequestForm = Depends(),
    db: Session = Depends(get_db),
):
    try:
        conn = Connection(
            server=DOMAIN_SERVER,
            user=f"revenue\\{form_data.username}",
            password=form_data.password,
            auto_bind=True,  # Must be True to allow authentication.
        )
    except Exception:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid domain username or password.",
        )

    user = db.query(Users).filter(Users.username == form_data.username).first()
    if not user:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="User not found in database.",
        )

    # Increment login count
    user.login_count += 1
    user.last_active = datetime.now()
    user.currently_active = True
    db.commit()
    db.refresh(user)
    if user.timeout_flag:
        exp_period = ACCESS_TOKEN_EXPIRE_MINUTES
    else:
        exp_period = 60 * 24 * 30  # 30 days for non-timeout users
    token = create_access_token(user.username, user.id, timedelta(minutes=exp_period))
    encrypted_token = encrypt_token(token)
    response.set_cookie(
        key="access_token",
        value=encrypted_token,
        httponly=True,
        secure=SECURED_COOKIES_ONLY,
        samesite="strict",
        max_age=exp_period * 60,
    )
    return {
        "access_token": encrypted_token,
        "token_type": "bearer",
        "is_admin": user.is_admin,
        "currently_active": user.currently_active,
    }


@router.post("/logout")
async def logout(
    response: Response,
    db: Session = Depends(get_db),
    current_user: dict = Depends(get_current_user),
):
    user = db.query(Users).filter(Users.id == current_user["id"]).first()
    if not user:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="User not found.",
        )
    user.last_active = datetime.now()
    user.currently_active = False
    db.commit()
    db.refresh(user)
    response.delete_cookie("access_token")

    return {"message": "Logged out successfully."}


def decode_refresh_token(token: str):
    try:
        payload = jwt.decode(token, SECRET_KEY, algorithms=["HS256"])
        return payload["sub"]
    except jwt.ExpiredSignatureError:
        return None


@router.post("/refresh-token")
async def refresh_access_token(
    response: Response, current_user: dict = Depends(get_current_user)
):
    user = current_user.get("username")
    user_id = current_user.get("id")
    exp_period = ACCESS_TOKEN_EXPIRE_MINUTES
    new_token = create_access_token(user, user_id, timedelta(minutes=exp_period))
    new_token_encrypted = encrypt_token(token=new_token)
    response.set_cookie(
        key="access_token",
        value=new_token_encrypted,
        httponly=True,
        secure=SECURED_COOKIES_ONLY,
        samesite="strict",
        max_age=60 * exp_period,
    )

    return {
        "access_token": new_token_encrypted,
        "token_type": "bearer",
    }


@router.get("/check-session")
async def check_session(current_user: dict = Depends(get_current_user)):
    return {"message": "Your session is valid", "user": current_user}
