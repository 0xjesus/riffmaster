import os
from pathlib import Path

from dotenv import load_dotenv

API_DIR = Path(__file__).resolve().parent.parent
REPO_ROOT = API_DIR.parent.parent

load_dotenv(API_DIR / ".env")

DATA_DIR = Path(os.environ.get("RIFFMASTER_DATA_DIR", REPO_ROOT / "data"))
SONGS_DIR = DATA_DIR / "songs"
DB_PATH = DATA_DIR / "riffmaster.db"

OPENROUTER_API_KEY = os.environ.get("OPENROUTER_API_KEY", "")
AI_MODEL = os.environ.get("RIFFMASTER_AI_MODEL", "deepseek/deepseek-chat-v3.1")
OPENROUTER_URL = "https://openrouter.ai/api/v1/chat/completions"


def ensure_dirs() -> None:
    SONGS_DIR.mkdir(parents=True, exist_ok=True)
