# Work notes

## Phase 1: Backend works end to end

Done:
- Created `backend/.venv` and installed `requirements.txt` (Python 3.13.2). No new dependencies.
- Server starts with `uvicorn app.main:app --host 0.0.0.0 --port 8000` (no `--reload`).
  The MCP stdio subprocess starts fine on Windows; no code change was needed.
- Groq model: `.env` uses `openai/gpt-oss-120b`. It supports tool calling (the agent calls
  `search_documents`, `get_current_datetime` and `create_task` in the smoke test).
  `.env.example` and the default in `app/config.py` were changed from `llama-3.3-70b-versatile`
  to `openai/gpt-oss-120b`, so the defaults match the tested model.
- Added `backend/tests/smoke_test.py` (standard library only, calls the running API) and
  `backend/tests/mcp_test.py` (connects to the MCP server over stdio, lists and calls both tools).

Test results:
- `mcp_test.py`: tools listed `['create_task', 'get_current_datetime']`, both calls succeed. PASSED.
- `smoke_test.py`: all 9 checks PASSED (health, upload, RAG answer "18 days" with source
  `hr_policy.txt`, create_task with due date = tomorrow, get_current_datetime, .docx rejected with 400).

Decisions:
- "Tomorrow" is computed in Asia/Kolkata in the smoke test, because the MCP server uses that timezone.

Known issues:
- The first `/chat` call is slower: it starts the MCP subprocess and builds the graph.
  The first upload is also slower, because ChromaDB downloads the embedding model once (~80 MB).
