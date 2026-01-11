from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from data_discovery_chatbot.authentication import admin as admin_routes
from data_discovery_chatbot.authentication import auth as auth_routes
from data_discovery_chatbot.authentication import models
from data_discovery_chatbot.authentication.database import engine
from data_discovery_chatbot.chatbot import api as chatbot_routes

app = FastAPI(title="RRA Data Discovery Chatbot", version="1.0")
app.add_middleware(
    CORSMiddleware,
    allow_origins=[
        "http://localhost:5173",
        "http://127.0.0.1:5173",
        "http://localhost:3000",
        "http://127.0.0.1:5500",
        "http://127.0.0.1:3000",
        "http://localhost:8000",
        "http://127.0.0.1:8000",
    ],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(auth_routes.router)
app.include_router(chatbot_routes.router, prefix="/api")
app.include_router(admin_routes.router)
models.Base.metadata.create_all(bind=engine)

