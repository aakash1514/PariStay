# AI Knowledge Assistant

A mobile app where you upload PDF or TXT documents, ask questions about them, and give simple
commands like "create a task for tomorrow" or "what time is it?".

- Answers about documents come from **RAG** (retrieval-augmented generation) and show the **source file and page**.
- An **agent** decides on each question whether to search the documents or call an **MCP tool**.
- The app shows the answer, the sources, the tools used and the tool results.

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
                                                               │  • get_current_datetime  │
                                                               └──────────────────────────┘
```

## Tech stack

| Layer | Technology |
|---|---|
| Mobile | Expo SDK 58 (React Native), expo-document-picker |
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
| **RAG** | `backend/app/rag.py` → `extract_text()`, `ingest()`, `search()`; tool `search_documents()` in `agent.py` | On upload: read the text page by page (pypdf for PDF; a TXT is page 1), split it into 800-character chunks, store them. On a question: the agent calls `search_documents`, which returns the 4 closest chunks with file name and page. The LLM answers only from those chunks. |
| **Vector DB** | `backend/app/rag.py` → `_collection` | A ChromaDB persistent collection in `backend/data/chroma`. ChromaDB turns each chunk into an embedding with a small local model and finds similar chunks by vector distance. Each chunk keeps `source` and `page` metadata. |
| **MCP** | `backend/mcp_server/server.py` → `create_task()`, `get_current_datetime()`; client in `agent.py` → `MultiServerMCPClient` | A separate MCP server process with two tools. The backend starts it over stdio, asks it for its tool list, and gives those tools to the agent. `create_task` saves tasks to `backend/data/tasks.json`. |
| **API** | `backend/app/main.py` | `POST /upload` (PDF/TXT only, else 400), `GET /documents`, `POST /chat`, `GET /health`. |
| **Mobile** | `mobile/App.js`, `mobile/src/api.js` | One screen: upload button, document list, chat. Each answer shows sources, tools used and tool results. Errors (backend down, upload failure) appear as messages in the chat. |

## Setup

Requirements: Python 3.11+ (tested on 3.13), Node.js 20+ (tested on 24), a free Groq API key
(https://console.groq.com/keys).

### 1. Backend

```bash
cd backend
python -m venv .venv
.venv\Scripts\activate            # macOS/Linux: source .venv/bin/activate
pip install -r requirements.txt
copy .env.example .env            # macOS/Linux: cp .env.example .env   — then set GROQ_API_KEY
```

### 2. Mobile app

```bash
cd mobile
npm install
copy .env.example .env            # set EXPO_PUBLIC_API_URL, e.g. http://192.168.1.10:8000
```

Use your laptop's Wi-Fi IP (`ipconfig`), not `localhost`: the phone must reach the laptop over the network.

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
python tests/smoke_test.py        # end-to-end API test (health, upload, RAG, tools, .docx rejected)
python tests/mcp_test.py          # MCP server alone: lists both tools and calls them
```

Both print `PASSED` at the end.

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
(it is gitignored), so put the backend URL in the profile before building:

```json
"preview": {
  "distribution": "internal",
  "android": { "buildType": "apk" },
  "env": { "EXPO_PUBLIC_API_URL": "http://192.168.1.10:8000" }
}
```

## Demo

1. Start the backend and open the app.
2. Tap **Upload PDF / TXT** and pick `backend/sample_docs/hr_policy.txt` (copy it to the phone first).
3. Ask: "What is our company's annual leave policy?" → answer says 18 days, source `hr_policy.txt (p.1)`.
4. Ask: "Create a task to review the annual leave policy tomorrow." → tools used:
   `get_current_datetime`, `create_task`; the task result shows tomorrow's date.
5. Ask: "What is the current date and time?" → tool used: `get_current_datetime`.

## API

| Method | Path | Body | Returns |
|---|---|---|---|
| GET | `/health` | – | `{"status": "ok"}` |
| POST | `/upload` | multipart `file` (PDF/TXT) | `filename`, `chunks` (400 for other types) |
| GET | `/documents` | – | uploaded file names |
| POST | `/chat` | `{"message": "..."}` | `answer`, `tools_used`, `sources`, `tool_results` |

## Deploying the backend (Render)

1. New **Web Service** → connect this repo → **Root Directory**: `backend`.
2. **Build command**: `pip install -r requirements.txt`
3. **Start command**: `uvicorn app.main:app --host 0.0.0.0 --port $PORT`
4. **Environment variables**: `GROQ_API_KEY` (your key), `GROQ_MODEL=openai/gpt-oss-120b`,
   `PYTHON_VERSION=3.13.2`.
5. Put the Render URL (`https://<name>.onrender.com`) in `mobile/.env` and **rebuild the APK**.

Notes:
- ChromaDB (`backend/data/chroma`), uploaded files and `tasks.json` are local files. On the free
  tier the disk is not persistent, so they **reset on every redeploy or restart**. Upload the
  documents again after a deploy (or add a Render persistent disk mounted at `backend/data`).
- Free instances sleep when idle; the first request after sleep can take up to a minute.
- The embedding model and ChromaDB use a few hundred MB of RAM; the 512 MB free instance may be tight.

## Project structure

```
backend/
  app/main.py          FastAPI endpoints
  app/agent.py         LangGraph agent + MCP client
  app/rag.py           text extraction, chunking, ChromaDB
  app/config.py        settings from .env, data folders
  mcp_server/server.py MCP server (create_task, get_current_datetime)
  sample_docs/         sample HR policy for the demo
  tests/               smoke_test.py, mcp_test.py
mobile/
  App.js               the only screen
  src/api.js           backend calls
  app.json             Expo config (cleartext HTTP allowed on Android)
  eas.json             EAS build profiles
```
