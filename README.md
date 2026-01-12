# 🧠 RRA Data Discovery Chatbot

### **A central AI-powered platform designed to help data professionals discover, understand, and access institutional data and reports efficiently.**

---

## 📘 Overview

Data professionals in RRA often struggle to **find, understand, and access the right data** due to scattered sources and insufficient documentation. This slows down analysis and decision-making processes.  

The **RRA Data Discovery Chatbot** addresses this by acting as a **centralized, searchable knowledge base** that enables users to:

- **Locate data sources:** Identify where specific datasets and reports are stored
- **Support onboarding and collaboration:** Assist new staff and cross-functional teams in discovering and navigating available resources
- **Centralize institutional knowledge:** Serve as a single point of reference for data assets across departments

This system integrates **AI-powered conversational search** and **context-aware retrieval**, improving efficiency and data-driven decision-making.

---

## 🎯 Objectives

1. **Act as a central catalog:** Serve as a searchable knowledge base for all institutional data assets.  
2. **Locate data sources:** Guide users to the location of specific reports, datasets, and dashboards.  
3. **Support onboarding and collaboration:** Assist staff in navigating RRA’s data resources quickly.  
4. **Enable efficient decision-making:** Reduce the time spent searching for information and enhance productivity.

---

## 🏗️ Project Architecture

**Main Components:**

- Handles **authentication**, session management, and chat operations
- Stores **chat history** and user sessions in **PostgreSQL**
- Integrates **AI/LLM models** for answering user queries based on document 

## 1. **Authentication**
   - `/auth` → login, logout, session check
   - User roles and permissions
---
## 2. **Chat API**
   - `/api/chat/ask` → Ask a question and get AI response
   - `/api/chat/history/{session_id}` → Retrieve session chat history
   - `/api/chat/sessions` → Retrieve all sessions for a user

**Sample backend code (FastAPI setup):**
```python
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from data_discovery_chatbot.authentication import auth as auth_routes
from data_discovery_chatbot.chatbot import api as chatbot_routes

app = FastAPI(title="RRA Data Discovery Chatbot", version="1.0")
app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:5173"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(auth_routes.router)
app.include_router(chatbot_routes.router, prefix="/api")
```
---

## 3. Database (PostgreSQL)

**Stores:**
- User accounts and roles
- Chat sessions and messages
- Metadata for indexed documents

Supports efficient queries for context-aware responses.

---

## 4. AI / RAG Engine

- Uses LangChain for retrieval-augmented generation (RAG)
- Integrates PDFs and other structured documents as knowledge sources
- Provides context-aware answers leveraging:
  - Last 10 messages in the session
  - Relevant document chunks retrieved from embeddings
- Embedding models are pre-trained and stored locally for fast retrieval

**Sample RAG initialization:**
```python
def initialize_rag_pipeline():
    llm = get_llm()
    prompt = get_prompt()
    chain = {"context": RunnableLambda(retrieve_context), "question": RunnablePassthrough()} | prompt | llm
    return chain
```
---

## 🛠️ File Structure
```
RRA-Data-Discovery-Chatbot/
├── app.py # FastAPI entry point
├── data/ # Raw/intermediate data
├── models/ # ML / embedding models
├── pgvector/ # PostgreSQL vector extension
├── storage/ # Uploaded & processed documents
├── pyproject.toml # Poetry configuration
├── poetry.lock # Locked dependencies
└── data_discovery_chatbot/ # Core backend package
   ├── authentication/ # User auth & DB models
   ├── chatbot/ # AI, RAG, and chat logic
   ├── config.py # Central configuration
   └── init.py
```

---

### 🔐 `authentication/`
Handles user authentication, roles, and database models.  
**Key files:**
- `auth.py` → Login, logout, session validation  
- `admin.py` → Admin routes  
- `database.py` → DB connections  
- `models.py` → ORM models

### 🤖 `chatbot/`
Core AI and chat logic.  
**Key files:**
- `api.py` → Chat endpoints  
- `chat_store.py` → Chat history storage  
- `llm.py` → LLM initialization  
- `rag_engine.py` → RAG orchestration  
- `retriever.py` → Fetches relevant document chunks  
- `vector_store.py` → Embedding storage & similarity search  
- `ingestion.py`, `pdf_loader.py`, `text_splitter.py` → Document processing  

### ⚙️ `config.py`
Central config file for:
- Database connection
- Secret keys
- Model paths
- Environment settings
 
## 🏗️ Project workflow


![alt text](image.jpeg)


---

## ⚙️ Features

- 🔍 **Context-Aware Answers** → Uses AI + document embeddings  
- 👥 **Session Management** → Tracks chat history per user 
- 🏛 **Institutional Alignment** → Responses are aligned with RRA guidelines and procedures.
- 🌍 **Scalable & Extensible** →  Easy integration with other APIs

---


## 🚀 Getting Started

### **1. Clone the Repository**

```bash
git clone https://github.com/MarieMediatriceIradukunda/data-discovery-chatbot-backend.git
cd data-discovery-chatbot
```
---
### **2. Install Backend Dependencies with Poetry**

```bash
poetry install
```
---
### **3. Set Environment Variables**

Create a `.env` file in the root directory:

```bash
DATABASE_URL=postgresql+psycopg2://username:password@localhost:5432/rra_chatbot
SECRET_KEY=your_secret_key
EMBEDDING_MODEL_PATH=models/all-MiniLM-L6-v2
STORAGE_DIR=storage
ACCESS_TOKEN_EXPIRE_MINUTES=30
```
---
### **4. Setup Database**

```bash
createdb rra_chatbot
```
**Sample chat table schema:**
```sql
CREATE TABLE chat_history (
    id SERIAL PRIMARY KEY,
    session_id VARCHAR(255),
    username VARCHAR(255),
    user_msg TEXT,
    bot_msg TEXT,
    title VARCHAR(255),
    created_at TIMESTAMP DEFAULT NOW()
);
```
---

### **5. Run Backend**

```bash
poetry run uvicorn app:app --reload 
```
The backend will be available at `http://localhost:8000`.

---

## 👥 Contributors

**Project Lead:**  
   - Mediatrice IRADUKUNDA, Professional Data Scientist
   - Alleluia Mireille KIREZI,  Professional Data Scientist
   - Jean Bertrand CYIZA B., Data Engineer

**Institution:** Rwanda Revenue Authority (RRA)

**Team:** Data science

---

## 📄 License

This project is for **institutional use** under the Rwanda Revenue Authority.
