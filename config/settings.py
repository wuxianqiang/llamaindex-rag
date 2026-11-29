import os
from pathlib import Path

from dotenv import load_dotenv

load_dotenv()

BASE_DIR = Path(__file__).resolve().parent.parent

TARGET_URL = os.getenv(
    "TARGET_URL",
    "https://open.kuaishou.com/docs/develop/api-next/basic/ks.canIUse.html",
)
RAW_DIR = BASE_DIR / os.getenv("RAW_DIR", "data/raw")
PROCESSED_DIR = BASE_DIR / os.getenv("PROCESSED_DIR", "data/processed")

DASHSCOPE_API_KEY = os.getenv("DASHSCOPE_API_KEY", "")
DASHSCOPE_EMBEDDING_MODEL = os.getenv(
    "DASHSCOPE_EMBEDDING_MODEL",
    "text-embedding-v2",
)

MILVUS_URI = os.getenv("MILVUS_URI", "http://localhost:19530")
MILVUS_COLLECTION = os.getenv("MILVUS_COLLECTION", "ks_api_docs")
MILVUS_DIM = int(os.getenv("MILVUS_DIM", "1536"))

RAW_DIR.mkdir(parents=True, exist_ok=True)
PROCESSED_DIR.mkdir(parents=True, exist_ok=True)
