from __future__ import annotations

from typing import Dict, List, Set

import requests
from bs4 import BeautifulSoup  # type: ignore[import-untyped]
from loguru import logger


class SimpleWebsiteCrawler:
    """
    Minimal website crawler to ingest public documentation pages into the
    knowledge base via text extraction.

    This is intentionally conservative (same-domain links only, limited depth)
    to avoid unintended crawling.
    """

    def __init__(self, base_url: str, max_pages: int = 50, max_depth: int = 2) -> None:
        self.base_url = base_url.rstrip("/")
        self.max_pages = max_pages
        self.max_depth = max_depth

    def crawl(self) -> Dict[str, str]:
        """
        Crawl starting from base_url, returning a mapping of URL -> extracted text.
        """

        visited: Set[str] = set()
        to_visit: List[tuple[str, int]] = [(self.base_url, 0)]
        pages: Dict[str, str] = {}

        while to_visit and len(visited) < self.max_pages:
            url, depth = to_visit.pop(0)
            if url in visited or depth > self.max_depth:
                continue

            try:
                logger.info("Crawling page", extra={"url": url, "depth": depth})
                resp = requests.get(url, timeout=10)
                resp.raise_for_status()
            except Exception as exc:  # pragma: no cover - robustness over tests
                logger.error("Failed to fetch page", extra={"url": url, "error": str(exc)})
                continue

            visited.add(url)
            soup = BeautifulSoup(resp.text, "html.parser")
            text = soup.get_text(separator="\n", strip=True)
            pages[url] = text

            for a in soup.find_all("a", href=True):
                href = a["href"]
                if href.startswith("/"):
                    href = f"{self.base_url}{href}"
                if not href.startswith(self.base_url):
                    continue
                if href not in visited:
                    to_visit.append((href, depth + 1))

        return pages

