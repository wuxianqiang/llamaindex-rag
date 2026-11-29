import json
import logging
import re
from urllib.parse import urlparse

from config.settings import (
    TARGET_URL,
    RAW_DIR,
    PROCESSED_DIR,
    DASHSCOPE_API_KEY,
    DASHSCOPE_EMBEDDING_MODEL,
    MILVUS_URI,
    MILVUS_COLLECTION,
    MILVUS_DIM,
)
from crawler.fetcher import WebFetcher
from crawler.parser import parse_html
from ingestion.document import (
    build_document,
    to_llama_document,
    to_llama_documents,
)
from ingestion.milvus import save_documents

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s %(levelname)s %(name)s - %(message)s",
)
logger = logging.getLogger("kuaishou-rag-crawler")


def safe_filename(url: str) -> str:
    name = urlparse(url).path.rstrip("/").split("/")[-1] or "page"
    return re.sub(r"[^a-zA-Z0-9_.-]+", "_", name)


def main() -> None:
    fetcher = WebFetcher()
    try:
        logger.info("Starting SSG crawl with LlamaIndex reader: %s", TARGET_URL)
        html = fetcher.fetch(TARGET_URL)

        filename = safe_filename(TARGET_URL)
        raw_path = RAW_DIR / f"{filename}.html"
        raw_path.write_text(html, encoding="utf-8")
        logger.info("Saved raw HTML: %s", raw_path)

        parsed = parse_html(html, TARGET_URL)
        if not parsed["content"] or len(parsed["content"]) < 30:
            raise RuntimeError(
                "Extracted content is too short. Inspect the saved HTML and "
                "adjust CONTENT_SELECTORS in crawler/parser.py."
            )

        normalized = build_document(parsed, "SimpleWebPageReader", str(raw_path))
        llama_document = to_llama_document(normalized)
        section_documents = to_llama_documents(normalized)

        output_path = PROCESSED_DIR / f"{normalized['doc_id']}.json"
        output_path.write_text(
            json.dumps(normalized, ensure_ascii=False, indent=2),
            encoding="utf-8",
        )

        llama_output_path = PROCESSED_DIR / f"{normalized['doc_id']}.llama.json"
        llama_output_path.write_text(
            json.dumps(
                llama_document.model_dump(mode="json"),
                ensure_ascii=False,
                indent=2,
            ),
            encoding="utf-8",
        )

        logger.info("Saved normalized document: %s", output_path)
        logger.info("Saved LlamaIndex Document: %s", llama_output_path)
        logger.info(
            "Prepared %s section documents for vector indexing",
            len(section_documents),
        )

        indexed_count = save_documents(
            section_documents,
            api_key=DASHSCOPE_API_KEY,
            embedding_model=DASHSCOPE_EMBEDDING_MODEL,
            milvus_uri=MILVUS_URI,
            collection_name=MILVUS_COLLECTION,
            embedding_dimension=MILVUS_DIM,
        )

        result = {
            "doc_id": normalized["doc_id"],
            "title": normalized["title"],
            "url": normalized["url"],
            "content_length": len(normalized["content"]),
            "section_count": len(normalized["sections"]),
            "vector_count": indexed_count,
            "embedding_model": DASHSCOPE_EMBEDDING_MODEL,
            "embedding_dimension": MILVUS_DIM,
            "milvus_uri": MILVUS_URI,
            "milvus_collection": MILVUS_COLLECTION,
            "content_hash": normalized["content_hash"],
            "llama_document_id": llama_document.id_,
            "output": str(output_path),
            "llama_output": str(llama_output_path),
        }
        print(json.dumps(result, ensure_ascii=False, indent=2))
    finally:
        fetcher.close()


if __name__ == "__main__":
    main()
