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
    """Convert the complete normalized page into one LlamaIndex Document."""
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


def _section_to_text(section: dict) -> str:
    """Render one parsed section as embedding-ready text."""
    parts = []

    heading = section.get("heading", "").strip()
    if heading:
        parts.append(f"# {heading}")

    text = section.get("text", "").strip()
    if text:
        parts.append(text)

    for table in section.get("tables", []):
        if table.get("headers"):
            parts.append(" | ".join(table["headers"]))
        parts.extend(" | ".join(row) for row in table.get("rows", []))

    for code in section.get("code_blocks", []):
        parts.append(f"```\n{code}\n```")

    return "\n\n".join(parts).strip()


def to_llama_documents(data: dict) -> list[LlamaDocument]:
    """Convert parsed sections into independent, metadata-rich Documents.

    Stable section document IDs allow an existing page's chunks to be replaced
    before re-ingestion, rather than accumulating stale vectors in Milvus.
    """
    documents = []

    for index, section in enumerate(data.get("sections", [])):
        text = _section_to_text(section)
        if not text:
            continue

        metadata = {
            "doc_id": data["doc_id"],
            "title": data["title"],
            "url": data["url"],
            "category": data["category"],
            "section_index": index,
            "heading": section.get("heading", ""),
            "level": int(section.get("level", 0)),
            "content_hash": data["content_hash"],
            "source_domain": data["source_domain"],
        }

        documents.append(
            LlamaDocument(
                id_=f"{data['doc_id']}__section_{index}",
                text=text,
                metadata=metadata,
            )
        )

    if not documents and data.get("content", "").strip():
        documents.append(to_llama_document(data))

    return documents
