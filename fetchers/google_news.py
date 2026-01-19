"""Fetcher for Google News Haiti coverage."""

import logging
from datetime import datetime
from urllib.parse import quote_plus

import feedparser

import config
from .base import Article, BaseFetcher

logger = logging.getLogger(__name__)


class GoogleNewsFetcher(BaseFetcher):
    """Fetcher for Google News RSS feeds."""

    def fetch_headlines(self) -> list[Article]:
        """Fetch Haiti news from Google News RSS."""
        articles = []

        # Google News RSS feed URL for Haiti
        search_query = quote_plus(config.GOOGLE_NEWS_CONFIG["search_query"])
        rss_url = f"https://news.google.com/rss/search?q={search_query}&hl=en-US&gl=US&ceid=US:en"

        try:
            feed = feedparser.parse(rss_url)

            for entry in feed.entries[: config.GOOGLE_NEWS_CONFIG["max_results"]]:
                try:
                    # Parse publication date
                    published = None
                    if hasattr(entry, "published_parsed") and entry.published_parsed:
                        published = datetime(*entry.published_parsed[:6])

                    # Extract actual source from title (Google News format: "Title - Source")
                    title = entry.title
                    source = "Google News"
                    if " - " in title:
                        parts = title.rsplit(" - ", 1)
                        if len(parts) == 2:
                            title = parts[0]
                            source = f"Google News ({parts[1]})"

                    # Google News links redirect - try to get actual URL
                    url = entry.link

                    article = Article(
                        title=title,
                        url=url,
                        source=source,
                        language="english",  # Assume English for Google News US
                        text=entry.get("summary", ""),
                        published_date=published,
                    )
                    articles.append(article)

                except Exception as e:
                    logger.warning(f"Error parsing Google News entry: {e}")

            logger.info(f"Fetched {len(articles)} articles from Google News")

        except Exception as e:
            logger.error(f"Error fetching Google News: {e}")

        return articles

    def fetch_article_content(self, article: Article) -> Article:
        """Fetch full content for a Google News article."""
        # Google News URLs are redirects - follow them
        try:
            response = self.session.get(
                article.url,
                timeout=config.REQUEST_TIMEOUT,
                allow_redirects=True,
            )

            # Update URL to final destination
            if response.url != article.url:
                article.url = response.url

            # Now extract content from actual article page
            return super().fetch_article_content(article)

        except Exception as e:
            logger.warning(f"Error fetching Google News article content: {e}")
            return article
