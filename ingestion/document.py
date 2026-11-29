import hashlib
import json
import re
from datetime import datetime, timezone
from urllib.parse import urlparse


def make_doc_id(url: str) -> str:
    path = urlparse(url).path.rstrip("/")
    slug = path.split("/")[-1] or "document"
    return re.sub(r"[^a-zA-Z0-9_.-]+", "_", slug)


def build_document(
    parsed: dict,
    fetch_method: str,
    raw_html_path: str,
) -> dict:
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
