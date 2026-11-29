# AI Knowledge Assistant

A mobile app where you upload PDF or TXT documents, ask questions about them, and give simple commands like "create a task" or "what time is it?".

## How it works

```
Expo app  ──HTTP──▶  FastAPI backend
                        │
                        ▼
                  LangGraph agent (Groq LLM)
                   │                 │
         search_documents       MCP client ──stdio──▶ MCP server
                   │                                   ├─ create_task
                   ▼                                   └─ get_current_datetime
         ChromaDB (vector DB)
```

| Part | What it does | Code |
|---|---|---|
| LLM | Groq (`llama-3.3-70b-versatile`) understands the question and writes the answer | `backend/app/agent.py` |
| Agent | LangGraph loop: the LLM decides to search documents or call a tool | `backend/app/agent.py` |
| RAG | Read PDF/TXT → split into chunks → find the closest chunks → answer from them | `backend/app/rag.py` |
| Vector DB | ChromaDB stores chunk embeddings (local all-MiniLM-L6-v2) with source and page | `backend/app/rag.py` |
| MCP | One MCP server with `create_task` and `get_current_datetime` | `backend/mcp_server/server.py` |
| Mobile | Expo (React Native): upload, chat, shows sources and tool results | `mobile/App.js` |

## Tech stack

Expo (React Native) · FastAPI · LangGraph · LangChain · Groq · ChromaDB · MCP Python SDK

## Setup

### 1. Backend

```bash
cd backend
python -m venv .venv
.venv\Scripts\activate          # Windows  (macOS/Linux: source .venv/bin/activate)
pip install -r requirements.txt
copy .env.example .env          # then add your GROQ_API_KEY
uvicorn app.main:app --host 0.0.0.0 --port 8000
```

API docs: http://localhost:8000/docs

> On Windows, run uvicorn **without** `--reload`. The MCP server starts as a subprocess, and that needs the default event loop.

### 2. Mobile app

```bash
cd mobile
npm install
npx expo install expo-document-picker
copy .env.example .env          # set EXPO_PUBLIC_API_URL to your laptop's IP (ipconfig)
npx expo start
```

Scan the QR code with **Expo Go** on an Android phone on the same Wi-Fi.

### 3. Android APK

```bash
npm install -g eas-cli
eas build -p android --profile preview
```

## Demo

1. Upload `backend/sample_docs/hr_policy.txt`
2. "What is our company's annual leave policy?" → answer + source `hr_policy.txt (p.1)`
3. "Create a task to review the annual leave policy tomorrow." → agent calls `get_current_datetime`, then `create_task`
4. "What is the current date and time?" → agent calls `get_current_datetime`

## API

| Method | Path | Body | Returns |
|---|---|---|---|
| POST | `/upload` | file (PDF/TXT) | filename, chunk count |
| GET | `/documents` | – | uploaded file names |
| POST | `/chat` | `{"message": "..."}` | answer, tools_used, sources, tool_results |
