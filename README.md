# AI Knowledge Assistant

A mobile app where you upload PDF or TXT documents, ask questions about them, and give simple
commands like "create a task for tomorrow" or "what time is it?".

- Answers about documents come from **RAG** (retrieval-augmented generation) and show the **source file and page**.
- An **agent** decides on each question whether to search the documents or call an **MCP tool**.
- The app shows the answer, the sources, the tools used and the tool results.

## Try it

- Android APK: https://github.com/aakash1514/PariStay/releases/tag/v1.0
  (EAS build page: https://expo.dev/accounts/aakash2004/projects/ai-knowledge-assistant/builds/96dbc3eb-303b-4fe8-a8c9-caafb19d77f5)
- Live backend: https://ai-knowledge-assistant-zpg7.onrender.com (health check: `/health`)
- Install: open the link on an Android phone, download the APK, allow "Install unknown apps" when asked.
- Note: the backend is on Render's free plan. The first request after ~15 minutes of no use can take about a minute
  while the server wakes up. Uploaded documents and tasks reset when the server restarts.
- Quick demo: upload `backend/sample_docs/hr_policy.txt` (or any PDF/TXT), then try:
  1. "What is our company's annual leave policy?"
  2. "Create a task to review the annual leave policy tomorrow."
  3. "What tasks do I have tomorrow?"
  4. "What is the current date and time?"
  5. "Who won the 2018 FIFA World Cup?" (shows the not-in-documents guardrail)

## Architecture

```
┌──────────────┐  HTTP (JSON / multipart)  ┌──────────────────────────────────────────┐
│  Expo app    │ ────────────────────────▶ │ FastAPI backend (app/main.py)            │
│  (Android)   │ ◀──────────────────────── │  /upload  /documents  /chat  /health     │
└──────────────┘  answer, sources, tools   └───────┬───────────────────────┬──────────┘
                                                   │ /upload               │ /chat
                                                   ▼                       ▼
                                   ┌───────────────────────┐   ┌──────────────────────────┐
                                   │ RAG (app/rag.py)      │   │ LangGraph agent          │
                                   │ read PDF/TXT → chunk  │◀──│ (app/agent.py)           │
                                   │ → embed → store       │   │ LLM: Groq                │
                                   └──────────┬────────────┘   │ tools:                   │
                                              ▼                │  • search_documents (RAG)│
                                   ┌───────────────────────┐   │  • MCP tools ────────┐   │
                                   │ ChromaDB (vector DB)  │   └──────────────────────┼───┘
                                   │ backend/data/chroma   │          stdio (MCP)     ▼
                                   └───────────────────────┘   ┌──────────────────────────┐
                                                               │ MCP server               │
                                                               │ (mcp_server/server.py)   │
                                                               │  • create_task           │
                                                               │  • list_tasks            │
                                                               │  • get_current_datetime  │
                                                               └──────────────────────────┘
```

## Tech stack

| Layer | Technology |
|---|---|
| Mobile | Expo SDK 58 (React Native), expo-document-picker, react-native-markdown-display, @expo/vector-icons |
| Backend | Python 3.13, FastAPI, Uvicorn |
| Agent | LangGraph + LangChain |
| LLM | Groq (`openai/gpt-oss-120b`, supports tool calling) |
| Vector DB | ChromaDB with its default local embedding model (all-MiniLM-L6-v2, no API key) |
| MCP | MCP Python SDK (FastMCP server, stdio), `langchain-mcp-adapters` client |

## How each concept is implemented

| Concept | Where | In simple words |
|---|---|---|
| **LLM** | `backend/app/agent.py` → `_build_graph()` | `ChatGroq(...).bind_tools(tools)` creates the Groq model and tells it which tools exist. The LLM reads the question, picks a tool if needed, and writes the final answer. |
| **Agent** | `backend/app/agent.py` → `_build_graph()`, `agent_node()`, `run()` | A LangGraph graph with two nodes: `agent` (calls the LLM) and `tools` (runs the tool the LLM asked for). `tools_condition` loops back to the LLM after each tool, and stops when the LLM answers without a tool call. `run()` collects the answer, tools used, sources and tool results. |
| **RAG** | `backend/app/rag.py` → `extract_text()`, `ingest()`, `search()`; tool `search_documents()` in `agent.py` | On upload: read the text page by page (pypdf for PDF; a TXT is page 1), split it into chunks of about 400 characters (60 overlap), store them. Re-uploading a file with the same name replaces its old chunks. On a question: the agent calls `search_documents`, which returns the 4 closest chunks with file name and page. The LLM answers only from those chunks. |
| **Vector DB** | `backend/app/rag.py` → `_collection` | A ChromaDB persistent collection in `backend/data/chroma`. ChromaDB turns each chunk into an embedding with a small local model and finds similar chunks by vector distance. Each chunk keeps `source` and `page` metadata. |
| **MCP** | `backend/mcp_server/server.py` → `create_task()`, `list_tasks()`, `get_current_datetime()`; client in `agent.py` → `MultiServerMCPClient` | A separate MCP server process with three tools. The backend starts it over stdio, asks it for its tool list, and gives those tools to the agent. `create_task` saves tasks to `backend/data/tasks.json`; `list_tasks` returns them, optionally only those due on one date (`YYYY-MM-DD`). |
| **API** | `backend/app/main.py` | `POST /upload` (PDF/TXT only, else 400), `GET /documents`, `POST /chat`, `GET /health`. |
| **Mobile** | `mobile/App.js`, `mobile/src/components/`, `mobile/src/api.js` | One screen: header with upload button and document chips, chat. Answers are rendered as Markdown, with source chips ("Handbook p.1") and tool result chips. Shows "Thinking…" / "Uploading <name>…" while waiting, and example prompts when the chat is empty. Errors (backend down, upload failure) appear as messages in the chat. |

## Observability (LangSmith)

LangSmith records every chat as a trace, so you can see each step: the LLM calls, the tools it chose,
the retrieved chunks, timings and errors. It is **optional**: if `LANGSMITH_TRACING` is not `true`,
nothing is sent and the app works the same.

- Turn it on in `backend/.env`: `LANGSMITH_TRACING=true`, `LANGSMITH_API_KEY=...`, `LANGSMITH_PROJECT=...`
  (key from https://smith.langchain.com).
- `app/config.py` loads `.env`, and `app/main.py` imports it first, so LangChain/LangGraph see the
  settings before they run and tracing starts automatically.
- `agent.run()` names each chat trace `knowledge-assistant-chat`, with the tag `chat` and the question
  length as metadata.
- `rag.ingest` and `rag.search` use `@traceable`, so uploads and document searches also show up
  (`rag.search` appears inside the chat trace).
- The `langsmith` package is already installed with `langchain-core`; no extra dependency.

## Guardrails

Small checks in plain Python. Most are in `backend/app/guardrails.py`; the table says where each one is used.

| Guardrail | What it does | Where |
|---|---|---|
| Message length | Empty messages or messages over 1000 characters get a 400. | `guardrails.check_message()`, called in `main.py` `/chat` |
| Prompt injection | Messages with phrases like "ignore previous instructions", "reveal your system prompt" or "you are now" are blocked with a polite 400. The pattern list is `INJECTION_PATTERNS`. | `guardrails.check_message()` |
| Upload type and size | Only PDF/TXT, not empty, at most 10 MB, else 400. | `guardrails.check_upload()`, called in `main.py` `/upload` |
| No text in file | If no text can be read (for example, a scanned PDF), the upload gets a 400 and the file is not kept. | `guardrails.check_extracted_text()`, called in `rag.ingest()` |
| Agent step limit | The LangGraph run stops after 10 steps (`recursion_limit`), so it cannot loop forever. The user gets a friendly message. | `agent.run()`, `AGENT_RECURSION_LIMIT` |
| LLM/tool errors | Any error during the agent run is logged on the server; the user gets a friendly message instead of a 500. | `agent.run()` |
| Task input | `create_task`: the title must be 1-200 characters; `due_date` must be `YYYY-MM-DD` and not in the past. Bad input returns an error result and nothing is saved. `list_tasks`: `due_date` must be `YYYY-MM-DD`. | `mcp_server/server.py` `create_task()`, `list_tasks()` |
| Timezone | `get_current_datetime` with an unknown timezone falls back to Asia/Kolkata and says so in a `note`. | `mcp_server/server.py` `get_current_datetime()` |
| Relevance filter | Retrieved chunks with a vector distance above `RAG_MAX_DISTANCE` (1.5) are dropped, so unrelated text is not used. | `rag.search()`, value in `config.py` |
| "Not found" answer | If the agent searched the documents but nothing passed the filter, the answer is "I could not find this information in the uploaded documents." The LLM cannot answer from its own knowledge. | `agent.run()` |

## Security

A simple protection layer for a demo app, in `backend/app/security.py` (used in `app/main.py`).

- **API key.** `/upload`, `/documents` and `/chat` need the header `X-API-Key: <APP_API_KEY>`. A missing
  or wrong key gets a 401. The key is compared with `secrets.compare_digest` (constant time).
  `/health` and `/docs` stay open. If `APP_API_KEY` is empty, the check is skipped (local development
  only) and the server logs a warning at startup. The app sends `EXPO_PUBLIC_API_KEY`, which must
  have the same value.
- **Rate limits** per client IP, over a sliding 60-second window: `/chat` 20, `/upload` 5, other
  protected endpoints 60 per minute. Over the limit gets a 429. Change them with
  `RATE_LIMIT_CHAT_PER_MIN`, `RATE_LIMIT_UPLOAD_PER_MIN` and `RATE_LIMIT_OTHER_PER_MIN`. The client IP comes from the
  `CF-Connecting-IP` header, which Cloudflare (in front of Render web services) sets to the real client
  IP; Cloudflare rejects requests where a client sends this header itself. Without it (local
  development), the direct connection's IP is used. `X-Forwarded-For` is not used, because proxies
  append to it and its first value is whatever the client sent, so a client could fake it to avoid the limit.
- The app shows "Invalid API key" for a 401 and "Too many requests, wait a minute" for a 429.

Limitations:
- The key is **built into the APK**, so anyone who unpacks the APK can read it. It stops casual
  abuse (random scanners, people who only know the URL), not a determined attacker.
- The rate limiter keeps its counters in the server's memory: they reset on restart and are not
  shared between processes. That is fine for one free Render instance; production would use Redis.
- `CF-Connecting-IP` is only trustworthy when requests come through Cloudflare (Render's public URL).
  If the server were reached directly, a client could fake it.
- Production would use real user authentication (JWT/OAuth) and keep each user's documents separate.
  Today every client shares the same documents.

## Setup

Requirements: Python 3.11+ (tested on 3.13), Node.js 20+ (tested on 24), a free Groq API key
(https://console.groq.com/keys).

### 1. Backend

```bash
cd backend
python -m venv .venv
.venv\Scripts\activate            # macOS/Linux: source .venv/bin/activate
pip install -r requirements.txt
copy .env.example .env            # macOS/Linux: cp .env.example .env   — then set GROQ_API_KEY and APP_API_KEY
```

### 2. Mobile app

```bash
cd mobile
npm install
copy .env.example .env            # set EXPO_PUBLIC_API_URL (e.g. http://192.168.1.10:8000) and EXPO_PUBLIC_API_KEY
```

Use your laptop's Wi-Fi IP (`ipconfig`), not `localhost`: the phone must reach the laptop over the network.
`EXPO_PUBLIC_API_KEY` must be the same as `APP_API_KEY` in `backend/.env`. Make a random key with
`python -c "import secrets; print(secrets.token_urlsafe(32))"`.

## Run

Backend:

```bash
cd backend
.venv\Scripts\activate
uvicorn app.main:app --host 0.0.0.0 --port 8000
```

API docs: http://localhost:8000/docs

> On Windows, run uvicorn **without** `--reload`. The MCP server runs as a subprocess, and that needs
> the default event loop.

Mobile (development, with Expo Go):

```bash
cd mobile
npx expo start
```

Scan the QR code with **Expo Go** on an Android phone on the same Wi-Fi.
If Windows Firewall asks, allow Python on private networks so the phone can reach port 8000.

## Test

With the backend running, in a second terminal:

```bash
cd backend
.venv\Scripts\activate
python tests/smoke_test.py        # end-to-end API test (health, upload, RAG, tools, guardrails)
python tests/mcp_test.py          # MCP server alone: lists both tools, calls them, checks bad input
python tests/rate_limit_test.py   # rate limiter unit test (no server needed)
```

All print `PASSED` at the end. `smoke_test.py` reads the API key from `APP_API_KEY` in the environment or
from `backend/.env`. On a Windows console that crashes printing Unicode answers (cp1252), run with `PYTHONIOENCODING=utf-8`.

## Android APK

**Important:** `EXPO_PUBLIC_API_URL` is baked into the APK when it is built. If the backend address
changes (for example, after deploying it to Render), you must rebuild the APK with the new URL in
`mobile/.env`.

### Option A: build locally (needs JDK 17+ and the Android SDK)

```bash
cd mobile
npx expo prebuild -p android
cd android
set ANDROID_HOME=%LOCALAPPDATA%\Android\Sdk
gradlew assembleRelease
```

The APK is at `mobile/android/app/build/outputs/apk/release/app-release.apk`. It is signed with the
debug key, which is fine for a demo but not for the Play Store.

On Windows, the Android SDK/NDK path must not contain spaces (for example, a user folder like
`C:\Users\First Last`). Otherwise the native C++ link step fails with "undefined symbol" errors.
If that happens, use Option B.

### Option B: build in the cloud with EAS

```bash
cd mobile
npx eas-cli@latest login
npx eas-cli@latest build -p android --profile preview
```

The `preview` profile in `eas.json` builds an installable APK. EAS does **not** upload `mobile/.env`
(it is gitignored), so put the backend URL and the API key in the profile before building.
The committed `eas.json` has `"EXPO_PUBLIC_API_KEY": "REPLACE_ME"`. Replace it locally with the
real key and do **not** commit that change, or set it as an EAS environment variable instead:

```json
"preview": {
  "distribution": "internal",
  "android": { "buildType": "apk" },
  "env": {
    "EXPO_PUBLIC_API_URL": "http://192.168.1.10:8000",
    "EXPO_PUBLIC_API_KEY": "<same value as APP_API_KEY>"
  }
}
```

## Demo

1. Start the backend and open the app.
2. Tap **Upload PDF / TXT** and pick `backend/sample_docs/hr_policy.txt` (copy it to the phone first).
3. Ask: "What is our company's annual leave policy?" → answer says 18 days, source `hr_policy.txt (p.1)`.
4. Ask: "Create a task to review the annual leave policy tomorrow." → tools used:
   `get_current_datetime`, `create_task`; the task result shows tomorrow's date.
5. Ask: "What tasks do I have tomorrow?" → tools used: `get_current_datetime`, `list_tasks`; the task
   from step 4 is listed.
6. Ask: "What is the current date and time?" → tool used: `get_current_datetime`.

## API

Protected endpoints need the header `X-API-Key` (401 if missing or wrong) and return 429 when the rate
limit is hit.

| Method | Path | Body | Returns |
|---|---|---|---|
| GET | `/health` (open) | – | `{"status": "ok"}` |
| POST | `/upload` | multipart `file` (PDF/TXT, max 10 MB) | `filename`, `chunks` (400 for other types, too large, or no text) |
| GET | `/documents` | – | uploaded file names |
| POST | `/chat` | `{"message": "..."}` (max 1000 chars) | `answer`, `tools_used`, `sources`, `tool_results` (400 for empty, too long, or prompt injection) |

## Deploying the backend (Render)

Current deployment: https://ai-knowledge-assistant-zpg7.onrender.com (health check: `/health`).

1. New **Web Service** → connect this repo → **Root Directory**: `backend`.
2. **Build command**: `pip install -r requirements.txt`
3. **Start command**: `uvicorn app.main:app --host 0.0.0.0 --port $PORT`
4. **Environment variables**: `GROQ_API_KEY` (your key), `GROQ_MODEL=openai/gpt-oss-120b`,
   `PYTHON_VERSION=3.13.2`, `APP_API_KEY` (a long random value). Optional: `LANGSMITH_TRACING`, `LANGSMITH_API_KEY`, `LANGSMITH_PROJECT`.
5. Put the Render URL (`https://<name>.onrender.com`) in `mobile/.env` and **rebuild the APK**.

Notes:
- ChromaDB (`backend/data/chroma`), uploaded files and `tasks.json` are local files. On the free
  tier the disk is not persistent, so **every redeploy or restart deletes `tasks.json`, the uploaded
  files and their chunks**. Upload the
  documents again after a deploy (or add a Render persistent disk mounted at `backend/data`).
- Free instances sleep when idle; the first request after sleep can take up to a minute.
- The embedding model and ChromaDB use a few hundred MB of RAM; the 512 MB free instance may be tight.

## Project structure

```
backend/
  app/main.py          FastAPI endpoints
  app/agent.py         LangGraph agent + MCP client
  app/rag.py           text extraction, chunking, ChromaDB
  app/config.py        settings from .env, data folders, RAG distance threshold
  app/guardrails.py    input checks, limits and fallback messages
  app/security.py      API key check and rate limiter
  mcp_server/server.py MCP server (create_task, list_tasks, get_current_datetime)
  sample_docs/         sample HR policy for the demo
  tests/               smoke_test.py, mcp_test.py, rate_limit_test.py
mobile/
  App.js               the only screen (state, upload, send)
  src/components/      Header, MessageBubble, Chip, EmptyState, Composer, theme
  src/api.js           backend calls
  app.json             Expo config (cleartext HTTP allowed on Android)
  eas.json             EAS build profiles
```
