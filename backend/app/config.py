"""Settings and folder paths, read from backend/.env."""
import os
from pathlib import Path

from dotenv import load_dotenv

BASE_DIR = Path(__file__).resolve().parent.parent
# Loads GROQ_* and the optional LANGSMITH_* settings. LangChain/LangGraph read LANGSMITH_TRACING from
# the environment, so main.py imports this module before anything else.
load_dotenv(BASE_DIR / ".env")

GROQ_API_KEY = os.getenv("GROQ_API_KEY", "")
GROQ_MODEL = os.getenv("GROQ_MODEL", "openai/gpt-oss-120b")

# Shared API key the app sends in the X-API-Key header. Empty = check is off (local development only).
APP_API_KEY = os.getenv("APP_API_KEY", "")

# Requests per minute per client IP (see app/security.py). Override with env vars.
RATE_LIMIT_CHAT_PER_MIN = int(os.getenv("RATE_LIMIT_CHAT_PER_MIN", "20"))
RATE_LIMIT_UPLOAD_PER_MIN = int(os.getenv("RATE_LIMIT_UPLOAD_PER_MIN", "5"))
RATE_LIMIT_OTHER_PER_MIN = int(os.getenv("RATE_LIMIT_OTHER_PER_MIN", "60"))

DATA_DIR = BASE_DIR / "data"
UPLOAD_DIR = DATA_DIR / "uploads"   # uploaded PDF / TXT files
CHROMA_DIR = DATA_DIR / "chroma"    # vector database files

# RAG guardrail: chunks with a vector distance above this are treated as unrelated and dropped.
# ChromaDB's default metric is squared L2 (lower = more similar). Measured on sample_docs/hr_policy.txt:
# related questions 0.82-1.35, unrelated questions (football, cooking, geography) 1.92-2.06.
RAG_MAX_DISTANCE = 1.5
# Keep only chunks whose distance is within this margin of the best (closest) chunk, so weaker matches
# from other pages are not listed as sources next to the page that actually answers the question.
RELATIVE_MARGIN = 0.25

for folder in (UPLOAD_DIR, CHROMA_DIR):
    folder.mkdir(parents=True, exist_ok=True)
