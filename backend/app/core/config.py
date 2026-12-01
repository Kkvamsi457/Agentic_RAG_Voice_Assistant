
from pathlib import Path
import os
from dotenv import load_dotenv

BASE_DIR = Path(__file__).resolve().parents[2]
load_dotenv(BASE_DIR / ".env", override=True)

MONGO_URL = os.getenv("MONGODB_URL", "")
MONGO_DB = os.getenv("MONGODB_DB", "atlas_agentic_rag")
SECRET = os.getenv("AUTH_SECRET_KEY", "")
TOKEN_TTL = int(os.getenv("AUTH_TOKEN_TTL_SECONDS", "28800"))

DATA_DIR = BASE_DIR / "data"

VECTOR_COLLECTION_NAME = os.getenv(
    "VECTOR_COLLECTION_NAME", "document_chunks"
)
VECTOR_INDEX_NAME = os.getenv(
    "VECTOR_INDEX_NAME", "document_chunks_vector_index"
)
VECTOR_PATH = os.getenv("VECTOR_PATH", "embedding")
VECTOR_DIMENSIONS = int(os.getenv("VECTOR_DIMENSIONS", "384"))

OLLAMA_URL = os.getenv(
    "OLLAMA_URL", "http://127.0.0.1:11434"
)
OLLAMA_MODEL = os.getenv("OLLAMA_MODEL", "qwen2.5:3b")

# Embedding and retrieval configuration
EMBEDDING_MODEL = os.getenv(
    "EMBEDDING_MODEL",
    "sentence-transformers/all-MiniLM-L6-v2",
)

CHUNK_SIZE = int(os.getenv("CHUNK_SIZE", "1000"))
CHUNK_OVERLAP = int(os.getenv("CHUNK_OVERLAP", "200"))
TOP_K = int(os.getenv("TOP_K", "5"))
MAX_TOOL_STEPS = int(os.getenv("MAX_TOOL_STEPS", "3"))

EMBEDDING_BATCH_SIZE = max(
    1, int(os.getenv("EMBEDDING_BATCH_SIZE", "32"))
)
VECTOR_UPSERT_BATCH_SIZE = max(
    1, int(os.getenv("VECTOR_UPSERT_BATCH_SIZE", "128"))
)

# Local voice configuration
VOICE_INPUT_ENABLED = (
    os.getenv("VOICE_INPUT_ENABLED", "true").lower() == "true"
)
VOICE_OUTPUT_ENABLED = (
    os.getenv("VOICE_OUTPUT_ENABLED", "true").lower() == "true"
)

# faster-whisper configuration
STT_MODEL = os.getenv("STT_MODEL", "small")
STT_DEVICE = os.getenv("STT_DEVICE", "cpu")
STT_COMPUTE_TYPE = os.getenv("STT_COMPUTE_TYPE", "int8")
STT_BEAM_SIZE = int(os.getenv("STT_BEAM_SIZE", "5"))
STT_CPU_THREADS = int(os.getenv("STT_CPU_THREADS", "4"))

# Piper voice configuration
PIPER_MODEL_DIR = Path(
    os.getenv(
        "PIPER_MODEL_DIR",
        str(BASE_DIR / "models" / "piper")
    )
)

PIPER_VOICE_EN = os.getenv(
    "PIPER_VOICE_EN",
    str(PIPER_MODEL_DIR / "en_US-lessac-medium.onnx")
)

PIPER_VOICE_HI = os.getenv(
    "PIPER_VOICE_HI",
    str(PIPER_MODEL_DIR / "hi_IN-pratham-medium.onnx")
)

PIPER_VOICE_TE = os.getenv(
    "PIPER_VOICE_TE",
    str(PIPER_MODEL_DIR / "te_IN-maya-medium.onnx")
)

VOICE_MAX_UPLOAD_BYTES = int(
    os.getenv("VOICE_MAX_UPLOAD_BYTES", str(20 * 1024 * 1024))
)

TTS_MAX_CHARS = int(os.getenv("TTS_MAX_CHARS", "900"))
TTS_MAX_SENTENCES = int(os.getenv("TTS_MAX_SENTENCES", "7"))
