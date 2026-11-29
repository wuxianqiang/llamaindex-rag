import json
import logging
import re
from urllib.parse import urlparse

from config.settings import TARGET_URL, RAW_DIR, PROCESSED_DIR
from crawler.fetcher import WebFetcher
from crawler.parser import parse_html
from ingestion.document import build_document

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
        logger.info("Starting SSG crawl: %s", TARGET_URL)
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

        document = build_document(parsed, "requests", str(raw_path))
        output_path = PROCESSED_DIR / f"{document['doc_id']}.json"
        output_path.write_text(
            json.dumps(document, ensure_ascii=False, indent=2),
            encoding="utf-8",
        )

        logger.info("Saved structured document: %s", output_path)
        print(
            json.dumps(
                {
                    "doc_id": document["doc_id"],
                    "title": document["title"],
                    "url": document["url"],
                    "content_length": len(document["content"]),
                    "section_count": len(document["sections"]),
                    "content_hash": document["content_hash"],
                    "output": str(output_path),
                },
                ensure_ascii=False,
                indent=2,
            )
        )
    finally:
        fetcher.close()


if __name__ == "__main__":
    main()
