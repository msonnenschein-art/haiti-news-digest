"""Fetchers for Haitian radio station websites."""

import logging
from urllib.parse import urljoin

import config
from .base import Article, BaseFetcher

logger = logging.getLogger(__name__)


class RadioStationFetcher(BaseFetcher):
    """Fetcher for Haitian radio station news websites."""

    def fetch_headlines(self) -> list[Article]:
        """Fetch headlines from all radio station sources."""
        articles = []

        for source_name, source_config in config.RADIO_STATION_SOURCES.items():
            try:
                source_articles = self._fetch_station(source_name, source_config)
                articles.extend(source_articles)
                logger.info(f"Fetched {len(source_articles)} articles from {source_name}")

            except Exception as e:
                logger.error(f"Error fetching from {source_name}: {e}")

        return articles

    def _fetch_station(self, source_name: str, source_config: dict) -> list[Article]:
        """Fetch articles from a radio station website."""
        articles = []
        base_url = source_config.get("url", "")

        soup = self.fetch_page(base_url)
        if not soup:
            return articles

        # Find article links
        seen_urls = set()

        # Common patterns for radio station news sections
        selectors = [
            "article h2 a",
            "article h3 a",
            ".news-item a",
            ".post-title a",
            ".entry-title a",
            ".actualite a",
            ".actu-item a",
            "h2.title a",
            "h3.title a",
            ".card-title a",
        ]

        for selector in selectors:
            for element in soup.select(selector)[:10]:
                href = element.get("href", "")
                if not href or href.startswith("#"):
                    continue

                url = urljoin(base_url, href)

                if url in seen_urls:
                    continue
                seen_urls.add(url)

                # Skip non-article URLs
                if self._is_non_article_url(url):
                    continue

                title = element.get_text(strip=True)
                if title and len(title) >= 10:
                    article = Article(
                        title=title,
                        url=url,
                        source=source_name,
                        language=source_config.get("language", "french"),
                    )
                    articles.append(article)

        # Fallback: find headings with links
        if not articles:
            for heading in soup.find_all(["h1", "h2", "h3", "h4"])[:15]:
                link = heading.find("a")
                if link:
                    href = link.get("href", "")
                    if href and not href.startswith("#"):
                        url = urljoin(base_url, href)
                        if url not in seen_urls and not self._is_non_article_url(url):
                            title = link.get_text(strip=True)
                            if title and len(title) >= 10:
                                article = Article(
                                    title=title,
                                    url=url,
                                    source=source_name,
                                    language=source_config.get("language", "french"),
                                )
                                articles.append(article)
                                seen_urls.add(url)

        return articles[:15]  # Limit per source

    def _is_non_article_url(self, url: str) -> bool:
        """Check if URL is likely not an article."""
        non_article_patterns = [
            "/category/",
            "/tag/",
            "/author/",
            "/page/",
            "/contact",
            "/about",
            "/privacy",
            "/terms",
            "/login",
            "/podcasts",
            "/emissions",
            "/programmes",
            "/grille",
            "/live",
            "/stream",
            "facebook.com",
            "twitter.com",
            "instagram.com",
            "youtube.com",
        ]
        url_lower = url.lower()
        return any(pattern in url_lower for pattern in non_article_patterns)
