import logging

import requests

from config.settings import REQUEST_TIMEOUT, USER_AGENT

logger = logging.getLogger(__name__)


class WebFetcher:
    """Fetch pre-rendered SSG pages over HTTP; no browser automation."""

    def __init__(self) -> None:
        self.session = requests.Session()
        self.session.headers.update(
            {
                "User-Agent": USER_AGENT,
                "Accept": "text/html,application/xhtml+xml",
                "Accept-Language": "zh-CN,zh;q=0.9,en;q=0.8",
            }
        )

    def fetch(self, url: str) -> str:
        response = self.session.get(url, timeout=REQUEST_TIMEOUT)
        response.raise_for_status()

        # Let requests detect the response encoding, with UTF-8 as fallback.
        response.encoding = response.apparent_encoding or "utf-8"
        html = response.text

        if not html or len(html) < 500:
            raise ValueError(
                f"Fetched HTML is unexpectedly short ({len(html)} characters): {url}"
            )

        logger.info("Fetched %s (%d chars)", url, len(html))
        return html

    def close(self) -> None:
        self.session.close()
