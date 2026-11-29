import hashlib
import json
import re
from datetime import datetime, timezone
from urllib.parse import urlparse

from llama_index.core import Document as LlamaDocument


def make_doc_id(url: str) -> str:
    path = urlparse(url).path.rstrip("/")
    slug = path.split("/")[-1] or "document"
    return re.sub(r"[^a-zA-Z0-9_.-]+", "_", slug)


def build_document(
    parsed: dict,
    fetch_method: str,
    raw_html_path: str,
) -> dict:
    """Build the project's normalized, serialization-friendly document."""
    doc_id = make_doc_id(parsed["url"])
    canonical = json.dumps(
        {
            "title": parsed["title"],
            "content": parsed["content"],
            "sections": parsed["sections"],
        },
        ensure_ascii=False,
        sort_keys=True,
    )
    content_hash = hashlib.sha256(canonical.encode("utf-8")).hexdigest()

    return {
        "doc_id": doc_id,
        "title": parsed["title"],
        "url": parsed["url"],
        "category": "API基础",
        "updated_at": parsed.get("updated_at"),
        "api_signature": parsed.get("api_signature"),
        "min_base_library_version": parsed.get("min_base_library_version"),
        "min_devtools_version": parsed.get("min_devtools_version"),
        "content": parsed["content"],
        "sections": parsed["sections"],
        "content_hash": content_hash,
        "fetch_method": fetch_method,
        "raw_html_path": raw_html_path,
        "crawled_at": datetime.now(timezone.utc).isoformat(),
        "source_domain": urlparse(parsed["url"]).netloc,
    }


def to_llama_document(data: dict) -> LlamaDocument:
    """Convert normalized crawler output into LlamaIndex's canonical Document.

    Keep metadata values scalar so downstream node parsing and embedding
    components can consume them consistently. Detailed sections stay in the
    normalized JSON and in the document text, not nested metadata.
    """
    metadata = {
        key: value
        for key, value in data.items()
        if key not in {"content", "sections", "raw_html_path"}
        and value is not None
    }

    return LlamaDocument(
        id_=data["doc_id"],
        text=data["content"],
        metadata=metadata,
    )
