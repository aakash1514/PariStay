"""FastAPI backend for the mobile app."""
from app import config  # noqa: F401  (first import: loads .env so LangSmith tracing is set before LangChain runs)

from pathlib import Path

from fastapi import Depends, FastAPI, File, HTTPException, UploadFile
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel

from app import agent, guardrails, rag
from app.config import (
    RATE_LIMIT_CHAT_PER_MIN, RATE_LIMIT_OTHER_PER_MIN, RATE_LIMIT_UPLOAD_PER_MIN, UPLOAD_DIR,
)
from app.guardrails import GuardrailError
from app.security import rate_limit, require_api_key

app = FastAPI(title="AI Knowledge Assistant")
app.add_middleware(CORSMiddleware, allow_origins=["*"], allow_methods=["*"], allow_headers=["*"])


# Protected endpoints: rate limit first (so key guessing is limited too), then the API key check.
# /health and /docs have no dependencies, so they stay open.
def protected(bucket: str, limit: int) -> list:
    return [Depends(rate_limit(bucket, limit)), Depends(require_api_key)]


class ChatRequest(BaseModel):
    message: str


@app.get("/health")
def health():
    return {"status": "ok"}


@app.post("/upload", dependencies=protected("upload", RATE_LIMIT_UPLOAD_PER_MIN))
async def upload(file: UploadFile = File(...)):
    name = Path(file.filename or "").name
    content = await file.read()
    try:
        guardrails.check_upload(name, len(content))
    except GuardrailError as e:
        raise HTTPException(status_code=400, detail=str(e))

    path = UPLOAD_DIR / name
    path.write_bytes(content)
    try:
        chunks = rag.ingest(path)
    except GuardrailError as e:  # no text could be extracted
        path.unlink(missing_ok=True)
        raise HTTPException(status_code=400, detail=str(e))
    return {"filename": name, "chunks": chunks}


@app.get("/documents", dependencies=protected("other", RATE_LIMIT_OTHER_PER_MIN))
def documents():
    return {"documents": rag.list_documents()}


@app.post("/chat", dependencies=protected("chat", RATE_LIMIT_CHAT_PER_MIN))
async def chat(req: ChatRequest):
    try:
        message = guardrails.check_message(req.message)
    except GuardrailError as e:
        raise HTTPException(status_code=400, detail=str(e))
    return await agent.run(message)
