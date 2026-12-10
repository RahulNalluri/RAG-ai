# config.py
import os
from dotenv import load_dotenv

# Load .env file
load_dotenv()

# ── Paths ──────────────────────────────────────────
BASE_DIR        = os.path.dirname(os.path.abspath(__file__))
DATA_DIR        = os.path.join(BASE_DIR, "data")
DOCUMENTS_DIR   = os.path.join(DATA_DIR, "documents")
IMAGES_DIR      = os.path.join(DATA_DIR, "images")
SCREENSHOTS_DIR = os.path.join(DATA_DIR, "screenshots")
WHATSAPP_DIR    = os.path.join(DATA_DIR, "whatsapp_exports")
CREDENTIALS_DIR = os.path.join(DATA_DIR, "credentials")
CONTACTS_FILE   = os.path.join(DATA_DIR, "contacts.json")
PEOPLE_DIR      = os.path.join(DATA_DIR, "people")
CHROMA_DIR      = os.path.join(BASE_DIR, "chroma_db")

# ── Ollama ─────────────────────────────────────────
OLLAMA_BASE_URL  = "http://localhost:11434"
LLM_MODEL        = "llama3.2"
VISION_MODEL     = "llava"
EMBED_MODEL      = "nomic-embed-text"

# ── ChromaDB ───────────────────────────────────────
CHROMA_COLLECTION = "rag_ai_memory"

# ── Telegram ───────────────────────────────────────
TELEGRAM_BOT_TOKEN = os.getenv("TELEGRAM_BOT_TOKEN")
TELEGRAM_CHAT_ID   = os.getenv("TELEGRAM_CHAT_ID")

# ── Gmail ──────────────────────────────────────────
GMAIL_CREDENTIALS  = os.path.join(BASE_DIR, "credentials.json")
GMAIL_TOKEN        = os.path.join(BASE_DIR, "token.json")
GMAIL_TOKEN_2 = os.path.join(BASE_DIR, "token2.json")

# ── RAG settings ───────────────────────────────────
CHUNK_SIZE    = 500
CHUNK_OVERLAP = 50
TOP_K_RESULTS = 5


# Spotify
SPOTIFY_CLIENT_ID     = os.getenv("SPOTIFY_CLIENT_ID")
SPOTIFY_CLIENT_SECRET = os.getenv("SPOTIFY_CLIENT_SECRET")
SPOTIFY_REDIRECT_URI  = os.getenv("SPOTIFY_REDIRECT_URI")