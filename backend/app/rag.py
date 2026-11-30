"""RAG: read a document -> split into chunks -> embed + store in ChromaDB -> similarity search."""
from pathlib import Path

import chromadb
from langchain_text_splitters import RecursiveCharacterTextSplitter
from langsmith import traceable
from pypdf import PdfReader

from app import guardrails
from app.config import CHROMA_DIR, RAG_MAX_DISTANCE, RELATIVE_MARGIN

# ChromaDB's default embedding function (all-MiniLM-L6-v2) runs locally, so no API key is needed.
_client = chromadb.PersistentClient(path=str(CHROMA_DIR))
_collection = _client.get_or_create_collection("documents")
_splitter = RecursiveCharacterTextSplitter(chunk_size=400, chunk_overlap=60)


def extract_text(path: Path) -> list[tuple[int, str]]:
    """Return (page_number, text) pairs. A TXT file counts as one page."""
    if path.suffix.lower() == ".pdf":
        reader = PdfReader(str(path))
        return [(i + 1, page.extract_text() or "") for i, page in enumerate(reader.pages)]
    return [(1, path.read_text(encoding="utf-8", errors="ignore"))]


@traceable(name="rag.ingest", run_type="chain")
def ingest(path: Path) -> int:
    """Chunk a document and store the chunks (with source + page) in the vector DB. Returns chunk count.

    Raises GuardrailError if no text could be extracted (for example, a scanned PDF).
    """
    pages = extract_text(path)
    guardrails.check_extracted_text(pages)
    ids, docs, metas = [], [], []
    for page, text in pages:
        for j, chunk in enumerate(_splitter.split_text(text)):
            ids.append(f"{path.name}-p{page}-c{j}")
            docs.append(chunk)
            metas.append({"source": path.name, "page": page})
    # Re-uploading a file with the same name replaces its old chunks instead of adding duplicates.
    _collection.delete(where={"source": path.name})
    _collection.upsert(ids=ids, documents=docs, metadatas=metas)
    return len(docs)


@traceable(name="rag.search", run_type="retriever")
def search(query: str, k: int = 4) -> list[dict]:
    """Return up to k chunks similar to the query, closest first.

    A chunk is kept only if its distance is <= RAG_MAX_DISTANCE and within RELATIVE_MARGIN of the best chunk.
    """
    total = _collection.count()
    if total == 0:
        return []
    res = _collection.query(query_texts=[query], n_results=min(k, total))
    hits = sorted(zip(res["documents"][0], res["metadatas"][0], res["distances"][0]), key=lambda h: h[2])
    best = hits[0][2]
    return [
        {"text": doc, "source": meta["source"], "page": meta["page"], "distance": round(distance, 3)}
        for doc, meta, distance in hits
        if distance <= RAG_MAX_DISTANCE and distance <= best + RELATIVE_MARGIN
    ]


def list_documents() -> list[str]:
    metas = _collection.get(include=["metadatas"])["metadatas"]
    return sorted({m["source"] for m in metas})
