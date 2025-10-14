from datetime import datetime

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session

from .auth import CreateUserRequest, bcrypt_context, get_current_user
from .database import SessionLocal
from .models import Users

router = APIRouter(prefix="/admin", tags=["Admin Management"])


def get_db():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()


db_dependency = Depends(get_db)


# --- Helper ---
def verify_admin(current_user: dict, db: Session):
    user = db.query(Users).filter(Users.id == current_user["id"]).first()
    if not user or not user.is_admin:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="You are not authorized to perform this action.",
        )
    return user


# --- CREATE NEW USER ---
@router.post("/create-user", status_code=status.HTTP_201_CREATED)
def create_user(
    create_request: CreateUserRequest,
    db: Session = db_dependency,
    current_user: dict = Depends(get_current_user),
):
    verify_admin(current_user, db)

    existing_user = (
        db.query(Users).filter(Users.username == create_request.username).first()
    )
    if existing_user:
        raise HTTPException(status_code=400, detail="Username already exists")

    new_user = Users(
        username=create_request.username,
        email=create_request.email,
        first_name=create_request.first_name,
        last_name=create_request.last_name,
        department=create_request.department,
        division=create_request.division,
        p_title=create_request.p_title,
        p_level=create_request.p_level,
        is_admin=create_request.is_admin,
        hashed_password=bcrypt_context.hash(create_request.password),
        registration_date=datetime.now(),
        login_count=0,
        timeout_flag=create_request.timeout_flag,
        currently_active=False,
    )
    db.add(new_user)
    db.commit()
    db.refresh(new_user)
    return {"message": "User created successfully", "user_id": new_user.id}


# --- GET ALL USERS ---
@router.get("/users")
def list_users(
    db: Session = db_dependency, current_user: dict = Depends(get_current_user)
):
    verify_admin(current_user, db)
    users = db.query(Users).all()
    return users


# --- GET USER BY USERNAME ---
@router.get("/user/{user_name}")
def get_user(
    user_name: str,
    db: Session = db_dependency,
    current_user: dict = Depends(get_current_user),
):
    verify_admin(current_user, db)
    user = db.query(Users).filter(Users.username == user_name).first()
    if not user:
        raise HTTPException(status_code=404, detail="User not found")
    return user


# --- UPDATE USER ---
@router.put("/user/{user_name}")
def update_user(
    user_name: str,
    update_data: dict,
    db: Session = db_dependency,
    current_user: dict = Depends(get_current_user),
):
    verify_admin(current_user, db)
    user = db.query(Users).filter(Users.username == user_name).first()
    if not user:
        raise HTTPException(status_code=404, detail="User not found")

    for key, value in update_data.items():
        if hasattr(user, key) and key != "username" and key != "hashed_password":
            setattr(user, key, value)

    db.commit()
    db.refresh(user)
    return {"message": "User updated successfully"}


# --- ACTIVATE/DEACTIVATE USER ---
@router.put("/user/{user_name}/toggle-active")
def toggle_user_active(
    user_name: str,
    db: Session = db_dependency,
    current_user: dict = Depends(get_current_user),
):
    verify_admin(current_user, db)
    user = db.query(Users).filter(Users.username == user_name).first()
    if not user:
        raise HTTPException(status_code=404, detail="User not found")

    user.currently_active = not user.currently_active
    db.commit()
    return {
        "message": f"User {'activated' if user.currently_active else 'deactivated'} successfully"
    }


# --- DELETE USER ---
@router.delete("/user/{user_name}")
def delete_user(
    user_name: str,
    db: Session = db_dependency,
    current_user: dict = Depends(get_current_user),
):
    verify_admin(current_user, db)
    user = db.query(Users).filter(Users.username == user_name).first()
    if not user:
        raise HTTPException(status_code=404, detail="User not found")

    db.delete(user)
    db.commit()
    return {"message": "User deleted successfully"}
