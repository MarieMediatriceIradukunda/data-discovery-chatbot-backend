from datetime import datetime

from sqlalchemy import Boolean, Column, DateTime, Integer, String

from .database import Base


class Users(Base):
    __tablename__ = "chatbot_users"
    id = Column(Integer, primary_key=True, index=True)
    username = Column(String, unique=True, index=True, nullable=False)
    email = Column(String, unique=True, index=True, nullable=False)
    first_name = Column(String, nullable=False)
    last_name = Column(String, nullable=False)
    department = Column(String, nullable=True)
    division = Column(String, nullable=True)
    p_title = Column(String, nullable=True)
    p_level = Column(String, nullable=True)
    is_admin = Column(Boolean, default=False)
    hashed_password = Column(String, nullable=False)
    registration_date = Column(DateTime, default=datetime.now)
    login_count = Column(Integer, default=0)
    timeout_flag = Column(Boolean, default=True)
    last_active = Column(DateTime, default=datetime.now)
    currently_active = Column(
        Boolean, default=True
    )  # To track if user is currently active
