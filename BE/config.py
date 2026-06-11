"""
Central configuration for the RAG backend.

Every value can be overridden with an environment variable so the same code
runs unchanged in local dev, Docker, or CI. Defaults are tuned for a local
Ollama install.
"""

import os

from dotenv import load_dotenv

# Load variables from a local .env file if one exists. This is a no-op in
# environments where the variables are already exported.
load_dotenv()

# Absolute path of the directory containing this file. Everything else is
# anchored to it so the app works regardless of the current working directory.
BASE_DIR = os.path.abspath(os.path.dirname(__file__))


def _as_bool(value: str, default: bool = False) -> bool:
    """Parse common truthy strings from environment variables."""
    if value is None:
        return default
    return value.strip().lower() in {"1", "true", "yes", "on"}


class Config:
    # ----- Flask -----
    SECRET_KEY = os.getenv("SECRET_KEY", "change-me-in-production")
    DEBUG = _as_bool(os.getenv("FLASK_DEBUG"), default=True)

    # ----- File uploads -----
    UPLOAD_FOLDER = os.getenv("UPLOAD_FOLDER", os.path.join(BASE_DIR, "uploads"))
    ALLOWED_EXTENSIONS = {"pdf"}
    # Reject uploads larger than this (bytes). Default 50 MB.
    MAX_CONTENT_LENGTH = int(os.getenv("MAX_CONTENT_LENGTH", str(50 * 1024 * 1024)))

    # ----- SQLite / SQLAlchemy -----
    # Application metadata + unanswered questions live in a small SQLite file.
    SQLALCHEMY_DATABASE_URI = os.getenv(
        "DATABASE_URL", "sqlite:///" + os.path.join(BASE_DIR, "app.db")
    )
    SQLALCHEMY_TRACK_MODIFICATIONS = False

    # ----- ChromaDB -----
    CHROMA_DIR = os.getenv("CHROMA_DIR", os.path.join(BASE_DIR, "chroma_db"))
    CHROMA_COLLECTION = os.getenv("CHROMA_COLLECTION", "documents")

    # ----- Ollama -----
    OLLAMA_BASE_URL = os.getenv("OLLAMA_BASE_URL", "http://localhost:11434")
    OLLAMA_CHAT_URL = OLLAMA_BASE_URL + "/api/chat"
    OLLAMA_EMBEDDINGS_URL = OLLAMA_BASE_URL + "/api/embeddings"

    LLM_MODEL = os.getenv("LLM_MODEL", "qwen3:8b")
    EMBEDDING_MODEL = os.getenv("EMBEDDING_MODEL", "nomic-embed-text")

    # Network timeout (seconds) for Ollama calls. Generation can be slow on CPU.
    OLLAMA_TIMEOUT = int(os.getenv("OLLAMA_TIMEOUT", "300"))

    # ----- Chunking -----
    # Chunk size and overlap are measured in characters (cheap, model-agnostic).
    CHUNK_SIZE = int(os.getenv("CHUNK_SIZE", "1000"))
    CHUNK_OVERLAP = int(os.getenv("CHUNK_OVERLAP", "150"))

    # ----- Retrieval / RAG -----
    # How many chunks to pull from the vector store per question.
    TOP_K = int(os.getenv("TOP_K", "5"))
    # Cosine similarity in [0, 1]. A chunk is only considered "relevant" when its
    # similarity is at or above this threshold. Raise it to be stricter (fewer
    # hallucinations, more "not found"); lower it to be more permissive.
    SIMILARITY_THRESHOLD = float(os.getenv("SIMILARITY_THRESHOLD", "0.45"))

    # The exact sentence returned when the knowledge base cannot answer.
    NOT_FOUND_MESSAGE = (
        "I could not find this information in the uploaded documents."
    )
