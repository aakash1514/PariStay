"""FastAPI backend for the mobile app."""
from app import config  # noqa: F401  (first import: loads .env so LangSmith tracing is set before LangChain runs)

from pathlib import Path

from fastapi import FastAPI, File, HTTPException, UploadFile
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel

from app import agent, guardrails, rag
from app.config import UPLOAD_DIR
from app.guardrails import GuardrailError

app = FastAPI(title="AI Knowledge Assistant")
app.add_middleware(CORSMiddleware, allow_origins=["*"], allow_methods=["*"], allow_headers=["*"])


class ChatRequest(BaseModel):
    message: str


@app.get("/health")
def health():
    return {"status": "ok"}


@app.post("/upload")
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


@app.get("/documents")
def documents():
    return {"documents": rag.list_documents()}


@app.post("/chat")
async def chat(req: ChatRequest):
    try:
        message = guardrails.check_message(req.message)
    except GuardrailError as e:
        raise HTTPException(status_code=400, detail=str(e))
    return await agent.run(message)
