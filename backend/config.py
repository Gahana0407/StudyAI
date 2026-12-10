"""
StudyAI Backend Configuration
-----------------------------
Loads environment variables from `.env` (project root or `backend/.env`)
and provides structured configuration settings for Flask, Groq AI,
Firebase Firestore, and local storage fallback.
"""

import os
from pathlib import Path
from dotenv import load_dotenv

# Resolve key directories
BACKEND_DIR = Path(__file__).resolve().parent
PROJECT_ROOT = BACKEND_DIR.parent

# Load .env from project root first, then backend/.env if present
root_env = PROJECT_ROOT / ".env"
backend_env = BACKEND_DIR / ".env"
if root_env.exists():
    load_dotenv(dotenv_path=root_env, override=False)
if backend_env.exists():
    load_dotenv(dotenv_path=backend_env, override=False)


class Config:
    """Application configuration loaded from environment variables."""

    # Flask settings
    SECRET_KEY = os.getenv("FLASK_SECRET_KEY", "studyai-dev-secret-change-in-production")
    FLASK_ENV = os.getenv("FLASK_ENV", "development")
    PORT = int(os.getenv("PORT", os.getenv("FLASK_PORT", "5000")))
    # File upload settings
    UPLOAD_FOLDER = str(BACKEND_DIR / "uploads")
    DATA_FOLDER = str(BACKEND_DIR / "data")
    MAX_CONTENT_LENGTH = 10 * 1024 * 1024  # 10 MB max upload size
    ALLOWED_EXTENSIONS = {"pdf", "docx", "txt"}

    # Groq AI settings
    GROQ_API_KEY = os.getenv("GROQ_API_KEY", "").strip()
    GROQ_MODEL = os.getenv("GROQ_MODEL", "llama-3.3-70b-versatile").strip() or "llama-3.3-70b-versatile"
    MAX_AI_INPUT_CHARS = int(os.getenv("MAX_AI_INPUT_CHARS", "18000"))

    # Firebase Firestore settings
    FIREBASE_PROJECT_ID = os.getenv("FIREBASE_PROJECT_ID", "").strip()
    FIREBASE_CREDENTIALS_PATH = os.getenv("FIREBASE_CREDENTIALS_PATH", "").strip()

    # Auth token expiration (7 days in seconds)
    TOKEN_MAX_AGE_SECONDS = 7 * 24 * 60 * 60

    # CORS allowed origins
    CORS_ORIGINS = os.getenv(
    "CORS_ORIGINS",
    "http://localhost:5174,http://127.0.0.1:5174"
)

    @classmethod
    def ensure_directories(cls) -> None:
        """Create required local upload and data directories if missing."""
        os.makedirs(cls.UPLOAD_FOLDER, exist_ok=True)
        os.makedirs(cls.DATA_FOLDER, exist_ok=True)
