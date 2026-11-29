import os
from pathlib import Path

from dotenv import load_dotenv

load_dotenv()

BASE_DIR = Path(__file__).resolve().parent.parent

TARGET_URL = os.getenv(
    "TARGET_URL",
    "https://open.kuaishou.com/docs/develop/api-next/basic/ks.canIUse.html",
)
REQUEST_TIMEOUT = int(os.getenv("REQUEST_TIMEOUT", "30"))
RAW_DIR = BASE_DIR / os.getenv("RAW_DIR", "data/raw")
PROCESSED_DIR = BASE_DIR / os.getenv("PROCESSED_DIR", "data/processed")
USER_AGENT = os.getenv(
    "USER_AGENT",
    "Mozilla/5.0 (compatible; KuaishouRAGBot/1.0)",
)

RAW_DIR.mkdir(parents=True, exist_ok=True)
PROCESSED_DIR.mkdir(parents=True, exist_ok=True)
