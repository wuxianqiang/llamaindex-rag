import logging
from typing import Any

import requests
from bs4 import UnicodeDammit
from llama_index.core import Document
from llama_index.readers.web import SimpleWebPageReader

logger = logging.getLogger(__name__)


class EncodingAwareWebPageReader(SimpleWebPageReader):
    """SimpleWebPageReader-compatible reader with explicit HTML decoding.

    The upstream reader currently reads response.text directly. If a server
    sends an incorrect or missing charset, Chinese HTML can be decoded badly
    before our parser receives it.
    """

    def __init__(self) -> None:
        super().__init__(
            html_to_text=False,
            metadata_fn=lambda url: {"source_url": url},
            timeout=60,
            fail_on_error=True,
        )

    @staticmethod
    def _decode_html(response: requests.Response) -> str:
        # Inspect HTML declarations and byte patterns rather than blindly
        # trusting a potentially incorrect HTTP charset header.
        decoded = UnicodeDammit(response.content, is_html=True).unicode_markup

        if decoded is None or "\ufffd" in decoded:
            response.encoding = response.apparent_encoding or "utf-8"
            decoded = response.text

        if not decoded:
            raise UnicodeError(f"Unable to decode HTML from {response.url}")

        return decoded

    def load_data(self, urls: list[str]) -> list[Document]:
        documents: list[Document] = []

        for url in urls:
            response = requests.get(url, timeout=60)
            response.raise_for_status()
            html = self._decode_html(response)

            metadata: dict[str, Any] = {"url": url}
            if self._metadata_fn is not None:
                metadata.update(self._metadata_fn(url) or {})
                metadata.setdefault("url", url)

            documents.append(Document(text=html, id_=url, metadata=metadata))
            logger.info(
                "Fetched %s (%d chars, detected encoding: %s)",
                url,
                len(html),
                response.encoding or response.apparent_encoding,
            )

        return documents


class WebFetcher:
    """Fetch pre-rendered SSG HTML with an encoding-aware LlamaIndex reader."""

    def __init__(self) -> None:
        self.reader = EncodingAwareWebPageReader()

    def fetch(self, url: str) -> str:
        documents = self.reader.load_data([url])
        if not documents:
            raise RuntimeError(f"Web reader returned no document: {url}")

        html = documents[0].text
        if not html or len(html) < 500:
            raise ValueError(
                f"Fetched HTML is unexpectedly short ({len(html)} characters): {url}"
            )

        return html

    def close(self) -> None:
        return None
