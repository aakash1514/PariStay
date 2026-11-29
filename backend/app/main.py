"""FastAPI backend for the mobile app."""
from pathlib import Path

from fastapi import FastAPI, File, HTTPException, UploadFile
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel

from app import agent, rag
from app.config import UPLOAD_DIR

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
    if Path(name).suffix.lower() not in {".pdf", ".txt"}:
        raise HTTPException(status_code=400, detail="Only PDF or TXT files are allowed")
    path = UPLOAD_DIR / name
    path.write_bytes(await file.read())
    chunks = rag.ingest(path)
    return {"filename": name, "chunks": chunks}


@app.get("/documents")
def documents():
    return {"documents": rag.list_documents()}


@app.post("/chat")
async def chat(req: ChatRequest):
    if not req.message.strip():
        raise HTTPException(status_code=400, detail="Message is empty")
    return await agent.run(req.message)
