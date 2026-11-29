"""RAG: read a document -> split into chunks -> embed + store in ChromaDB -> similarity search."""
from pathlib import Path

import chromadb
from langchain_text_splitters import RecursiveCharacterTextSplitter
from pypdf import PdfReader

from app.config import CHROMA_DIR

# ChromaDB's default embedding function (all-MiniLM-L6-v2) runs locally, so no API key is needed.
_client = chromadb.PersistentClient(path=str(CHROMA_DIR))
_collection = _client.get_or_create_collection("documents")
_splitter = RecursiveCharacterTextSplitter(chunk_size=800, chunk_overlap=100)


def extract_text(path: Path) -> list[tuple[int, str]]:
    """Return (page_number, text) pairs. A TXT file counts as one page."""
    if path.suffix.lower() == ".pdf":
        reader = PdfReader(str(path))
        return [(i + 1, page.extract_text() or "") for i, page in enumerate(reader.pages)]
    return [(1, path.read_text(encoding="utf-8", errors="ignore"))]


def ingest(path: Path) -> int:
    """Chunk a document and store the chunks (with source + page) in the vector DB. Returns chunk count."""
    ids, docs, metas = [], [], []
    for page, text in extract_text(path):
        for j, chunk in enumerate(_splitter.split_text(text)):
            ids.append(f"{path.name}-p{page}-c{j}")
            docs.append(chunk)
            metas.append({"source": path.name, "page": page})
    if docs:
        _collection.upsert(ids=ids, documents=docs, metadatas=metas)
    return len(docs)


def search(query: str, k: int = 4) -> list[dict]:
    """Return the k chunks most similar to the query."""
    total = _collection.count()
    if total == 0:
        return []
    res = _collection.query(query_texts=[query], n_results=min(k, total))
    return [
        {"text": doc, "source": meta["source"], "page": meta["page"]}
        for doc, meta in zip(res["documents"][0], res["metadatas"][0])
    ]


def list_documents() -> list[str]:
    metas = _collection.get(include=["metadatas"])["metadatas"]
    return sorted({m["source"] for m in metas})
