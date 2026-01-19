"""Fetchers for international news sources covering Haiti."""

import logging
from datetime import datetime
from urllib.parse import urljoin

import feedparser

import config
from .base import Article, BaseFetcher

logger = logging.getLogger(__name__)


class InternationalFetcher(BaseFetcher):
    """Fetcher for international news sources."""

    def fetch_headlines(self) -> list[Article]:
        """Fetch Haiti-related headlines from international sources."""
        articles = []

        for source_name, source_config in config.INTERNATIONAL_SOURCES.items():
            try:
                source_articles = self._fetch_source(source_name, source_config)
                articles.extend(source_articles)
                logger.info(f"Fetched {len(source_articles)} articles from {source_name}")

            except Exception as e:
                logger.error(f"Error fetching from {source_name}: {e}")

        return articles

    def _fetch_source(self, source_name: str, source_config: dict) -> list[Article]:
        """Fetch articles from a single international source."""
        # Check if this is an RSS source
        if source_config.get("type") == "rss":
            return self._fetch_rss(source_name, source_config)

        # Otherwise try scraping
        url = source_config.get("url", source_config.get("search_url", ""))
        if not url:
            return []

        soup = self.fetch_page(url)
        if not soup:
            return []

        # Source-specific extraction
        if "Miami Herald" in source_name:
            return self._fetch_miami_herald(soup, source_name)
        elif "AP News" in source_name:
            return self._fetch_ap_news(soup, source_name, url)
        else:
            return self._fetch_generic(soup, source_name, url)

    def _fetch_rss(self, source_name: str, source_config: dict) -> list[Article]:
        """Fetch articles from RSS feed."""
        articles = []
        rss_url = source_config.get("rss", "")

        if not rss_url:
            return articles

        feed = feedparser.parse(rss_url)

        for entry in feed.entries[:10]:  # Limit to recent entries
            try:
                published = None
                if hasattr(entry, "published_parsed") and entry.published_parsed:
                    published = datetime(*entry.published_parsed[:6])

                # Get the actual article URL (not Google News redirect)
                url = entry.link
                if "news.google.com" in url and hasattr(entry, "source") and hasattr(entry.source, "href"):
                    url = entry.source.href
                elif "news.google.com" in url:
                    # Try to extract from the entry itself
                    url = entry.get("link", url)

                article = Article(
                    title=entry.title,
                    url=url,
                    source=source_name,
                    language=source_config.get("language", "english"),
                    text=entry.get("summary", ""),
                    published_date=published,
                )
                articles.append(article)
            except Exception as e:
                logger.warning(f"Error parsing RSS entry from {source_name}: {e}")

        return articles

    def _fetch_miami_herald(self, soup, source_name: str) -> list[Article]:
        """Fetch from Miami Herald Haiti section."""
        articles = []
        base_url = "https://www.miamiherald.com"

        # Find article cards
        for card in soup.select(".card, .package, article")[:15]:
            link = card.find("a")
            if not link:
                continue

            href = link.get("href", "")
            if not href or "haiti" not in href.lower():
                continue

            url = urljoin(base_url, href)

            # Get title from heading
            heading = card.find(["h2", "h3", "h4"])
            title = heading.get_text(strip=True) if heading else link.get_text(strip=True)

            if title and len(title) >= 10:
                article = Article(
                    title=title,
                    url=url,
                    source=source_name,
                    language="english",
                )
                articles.append(article)

        return articles

    def _fetch_ap_news(self, soup, source_name: str, base_url: str) -> list[Article]:
        """Fetch from AP News Haiti hub."""
        articles = []

        # Find story cards
        for card in soup.select(".PagePromo, .PageList-items-item, article")[:15]:
            link = card.find("a")
            if not link:
                continue

            href = link.get("href", "")
            if not href:
                continue

            url = urljoin(base_url, href)

            # Get title
            heading = card.find(["h2", "h3", "span.PagePromoContentIcons-text"])
            title = heading.get_text(strip=True) if heading else link.get_text(strip=True)

            if title and len(title) >= 10:
                article = Article(
                    title=title,
                    url=url,
                    source=source_name,
                    language="english",
                )
                articles.append(article)

        return articles

    def _fetch_generic(self, soup, source_name: str, base_url: str) -> list[Article]:
        """Generic article extraction for international sources."""
        articles = []
        seen_urls = set()

        # Look for article-like elements
        selectors = [
            "article",
            ".story",
            ".article",
            ".result",
            ".search-result",
            "[data-testid='search-result']",
        ]

        for selector in selectors:
            for element in soup.select(selector)[:15]:
                link = element.find("a")
                if not link:
                    continue

                href = link.get("href", "")
                if not href:
                    continue

                url = urljoin(base_url, href)

                if url in seen_urls:
                    continue
                seen_urls.add(url)

                # Check if Haiti-related
                text = element.get_text().lower()
                if "haiti" not in text:
                    continue

                # Get title
                heading = element.find(["h2", "h3", "h4"])
                title = heading.get_text(strip=True) if heading else link.get_text(strip=True)

                if title and len(title) >= 10:
                    article = Article(
                        title=title,
                        url=url,
                        source=source_name,
                        language="english",
                    )
                    articles.append(article)

        return articles
