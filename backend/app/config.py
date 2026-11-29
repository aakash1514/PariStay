"""Settings and folder paths, read from backend/.env."""
import os
from pathlib import Path

from dotenv import load_dotenv

BASE_DIR = Path(__file__).resolve().parent.parent
load_dotenv(BASE_DIR / ".env")

GROQ_API_KEY = os.getenv("GROQ_API_KEY", "")
GROQ_MODEL = os.getenv("GROQ_MODEL", "openai/gpt-oss-120b")

DATA_DIR = BASE_DIR / "data"
UPLOAD_DIR = DATA_DIR / "uploads"   # uploaded PDF / TXT files
CHROMA_DIR = DATA_DIR / "chroma"    # vector database files

for folder in (UPLOAD_DIR, CHROMA_DIR):
    folder.mkdir(parents=True, exist_ok=True)
