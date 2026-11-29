import logging
from typing import Any

from llama_index.readers.web import SimpleWebPageReader

logger = logging.getLogger(__name__)


class WebFetcher:
    """Fetch pre-rendered SSG HTML through LlamaIndex's official web reader.

    html_to_text=False is intentional: the BeautifulSoup parser needs the
    original HTML so it can preserve heading levels, tables, and code blocks.
    """

    def __init__(self) -> None:
        self.reader = SimpleWebPageReader(
            html_to_text=False,
            metadata_fn=lambda url: {"source_url": url},
        )

    def fetch(self, url: str) -> str:
        documents = self.reader.load_data([url])
        if not documents:
            raise RuntimeError(f"SimpleWebPageReader returned no document: {url}")

        html = documents[0].text
        if not html or len(html) < 500:
            raise ValueError(
                f"Fetched HTML is unexpectedly short ({len(html)} characters): {url}"
            )

        logger.info("Fetched %s (%d chars) with SimpleWebPageReader", url, len(html))
        return html

    def close(self) -> None:
        # SimpleWebPageReader manages its own requests internally.
        return None
