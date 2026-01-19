"""Fetchers for Haitian news sources."""

import logging
from datetime import datetime
from typing import Optional
from urllib.parse import urljoin

import feedparser

import config
from .base import Article, BaseFetcher

logger = logging.getLogger(__name__)


class HaitianNewsFetcher(BaseFetcher):
    """Fetcher for Haitian news sources."""

    def fetch_headlines(self) -> list[Article]:
        """Fetch headlines from all Haitian news sources."""
        articles = []

        for source_name, source_config in config.HAITIAN_NEWS_SOURCES.items():
            try:
                if source_config.get("type") == "rss":
                    source_articles = self._fetch_rss(source_name, source_config)
                else:
                    source_articles = self._fetch_scrape(source_name, source_config)

                articles.extend(source_articles)
                logger.info(f"Fetched {len(source_articles)} articles from {source_name}")

            except Exception as e:
                logger.error(f"Error fetching from {source_name}: {e}")

        return articles

    def _fetch_rss(self, source_name: str, source_config: dict) -> list[Article]:
        """Fetch articles from RSS feed."""
        articles = []
        rss_url = source_config.get("rss", "")

        if not rss_url:
            return articles

        feed = feedparser.parse(rss_url)

        for entry in feed.entries[:15]:  # Limit to recent entries
            try:
                published = None
                if hasattr(entry, "published_parsed") and entry.published_parsed:
                    published = datetime(*entry.published_parsed[:6])

                # Get the actual article URL (handle Google News redirects)
                url = entry.link
                if "news.google.com" in url and hasattr(entry, "source") and hasattr(entry.source, "href"):
                    url = entry.source.href

                article = Article(
                    title=entry.title,
                    url=url,
                    source=source_name,
                    language=source_config.get("language", "french"),
                    text=entry.get("summary", ""),
                    published_date=published,
                )
                articles.append(article)
            except Exception as e:
                logger.warning(f"Error parsing RSS entry from {source_name}: {e}")

        return articles

    def _fetch_scrape(self, source_name: str, source_config: dict) -> list[Article]:
        """Scrape articles from website."""
        articles = []
        base_url = source_config.get("url", "")

        soup = self.fetch_page(base_url)
        if not soup:
            return articles

        # Find article links using common patterns
        article_links = self._find_article_links(soup, base_url, source_name)

        for title, url in article_links[:15]:  # Limit to recent articles
            article = Article(
                title=title,
                url=url,
                source=source_name,
                language=source_config.get("language", "french"),
            )
            articles.append(article)

        return articles

    def _find_article_links(
        self, soup, base_url: str, source_name: str
    ) -> list[tuple[str, str]]:
        """Find article links on a page."""
        links = []
        seen_urls = set()

        # Source-specific extraction for complex sites
        if source_name == "Le Nouvelliste":
            return self._extract_nouvelliste_links(soup, base_url)
        elif source_name == "Gazette Haiti":
            return self._extract_gazette_links(soup, base_url)

        # Source-specific selectors
        selectors = self._get_source_selectors(source_name)

        for selector in selectors:
            elements = soup.select(selector)
            for element in elements:
                link = element.find("a") if element.name != "a" else element
                if not link:
                    continue

                href = link.get("href", "")
                if not href or href.startswith("#"):
                    continue

                url = urljoin(base_url, href)

                # Skip non-article URLs
                if self._is_non_article_url(url):
                    continue

                if url in seen_urls:
                    continue
                seen_urls.add(url)

                title = link.get_text(strip=True)
                if not title or len(title) < 10:
                    # Try to get title from parent or heading
                    heading = element.find(["h1", "h2", "h3", "h4"])
                    if heading:
                        title = heading.get_text(strip=True)

                if title and len(title) >= 10:
                    links.append((title, url))

        # Fallback: find all headings with links
        if not links:
            for heading in soup.find_all(["h1", "h2", "h3", "h4"]):
                link = heading.find("a")
                if link:
                    href = link.get("href", "")
                    if href and not href.startswith("#"):
                        url = urljoin(base_url, href)
                        if url not in seen_urls and not self._is_non_article_url(url):
                            title = link.get_text(strip=True)
                            if title and len(title) >= 10:
                                links.append((title, url))
                                seen_urls.add(url)

        return links

    def _extract_nouvelliste_links(self, soup, base_url: str) -> list[tuple[str, str]]:
        """Extract article links from Le Nouvelliste (JS-rendered site)."""
        links = []
        seen_urls = set()

        # Find all /article/ links
        for link in soup.find_all("a", href=True):
            href = link.get("href", "")
            if "/article/" in href:
                url = urljoin(base_url, href)
                if url in seen_urls:
                    continue
                seen_urls.add(url)

                # Get title from link text or nearby heading
                title = link.get_text(strip=True)
                if not title or len(title) < 10:
                    parent = link.parent
                    if parent:
                        heading = parent.find(["h1", "h2", "h3", "h4"])
                        if heading:
                            title = heading.get_text(strip=True)

                # Extract title from URL slug as fallback
                if not title or len(title) < 10:
                    parts = href.split("/")
                    if len(parts) > 2:
                        title = parts[-1].replace("-", " ").title()

                if title and len(title) >= 10:
                    links.append((title, url))

        return links[:15]

    def _extract_gazette_links(self, soup, base_url: str) -> list[tuple[str, str]]:
        """Extract article links from Gazette Haiti (Drupal site)."""
        links = []
        seen_urls = set()

        # Find all /node/ links (Drupal article URLs)
        for link in soup.find_all("a", href=True):
            href = link.get("href", "")
            if "/node/" in href and href not in ["/node/add", "/node/"]:
                url = urljoin(base_url, href)
                if url in seen_urls:
                    continue
                seen_urls.add(url)

                # Get title from link text
                title = link.get_text(strip=True)

                # If no title, try parent elements
                if not title or len(title) < 10:
                    parent = link.parent
                    for _ in range(3):  # Check up to 3 levels
                        if parent:
                            heading = parent.find(["h1", "h2", "h3", "h4", "h5"])
                            if heading:
                                title = heading.get_text(strip=True)
                                break
                            parent = parent.parent

                if title and len(title) >= 10:
                    links.append((title, url))

        return links[:15]

    def _get_source_selectors(self, source_name: str) -> list[str]:
        """Get CSS selectors for specific sources."""
        default_selectors = [
            "article h2 a",
            "article h3 a",
            ".post-title a",
            ".entry-title a",
            ".article-title a",
            ".news-title a",
            ".headline a",
            "h2.title a",
            "h3.title a",
        ]

        source_selectors = {
            "Le Nouvelliste": [
                ".card-article",
                ".article-card",
                ".news-card",
                "article",
                ".post-item",
                "h2 a",
                "h3 a",
            ],
            "Haiti Libre": [
                ".news-item",
                ".article-list-item",
                "article h2 a",
            ],
            "AyiboPost": [
                ".post-item",
                "article h2 a",
                ".card-title a",
            ],
            "Juno 7": [
                ".post",
                "article",
                ".news-block",
            ],
            "Loop Haiti": [
                ".story-card",
                ".loop-story",
                "article",
                ".news-item",
            ],
            "Gazette Haiti": [
                ".post",
                "article",
                ".entry",
                "h2 a",
                "h3 a",
            ],
            "Hebdo24": [
                ".post",
                "article",
                ".news-item",
                ".entry-title a",
                "h2 a",
            ],
            "Haiti Progres": [
                ".post",
                "article",
                ".entry",
                "h2 a",
                "h3 a",
            ],
            "Radio Metropole": [
                ".post",
                "article",
                ".news-item",
                "h2 a",
                "h3 a",
            ],
        }

        return source_selectors.get(source_name, default_selectors)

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
            "/register",
            "/search",
            "facebook.com",
            "twitter.com",
            "instagram.com",
            "youtube.com",
        ]
        url_lower = url.lower()
        return any(pattern in url_lower for pattern in non_article_patterns)
