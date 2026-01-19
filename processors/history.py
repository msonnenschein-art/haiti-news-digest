"""History tracking to avoid repeating articles across runs."""

import json
import logging
import os
from datetime import datetime, timedelta
from typing import Optional

import config
from fetchers.base import Article

logger = logging.getLogger(__name__)

# History file location (same directory as config)
HISTORY_FILE = os.path.join(os.path.dirname(config.__file__), "sent_history.json")

# How many days to keep in history
HISTORY_RETENTION_DAYS = 7


class HistoryTracker:
    """Tracks sent articles to avoid repeating content."""

    def __init__(self, history_file: str = HISTORY_FILE):
        self.history_file = history_file
        self.history = self._load_history()

    def _load_history(self) -> dict:
        """Load history from file."""
        if os.path.exists(self.history_file):
            try:
                with open(self.history_file, "r", encoding="utf-8") as f:
                    return json.load(f)
            except (json.JSONDecodeError, IOError) as e:
                logger.warning(f"Could not load history file: {e}")
        return {"sent_urls": {}, "sent_titles": {}}

    def _save_history(self) -> None:
        """Save history to file."""
        try:
            with open(self.history_file, "w", encoding="utf-8") as f:
                json.dump(self.history, f, indent=2, ensure_ascii=False)
        except IOError as e:
            logger.error(f"Could not save history file: {e}")

    def _cleanup_old_entries(self) -> None:
        """Remove entries older than retention period."""
        cutoff = (datetime.now() - timedelta(days=HISTORY_RETENTION_DAYS)).isoformat()

        # Clean URLs
        self.history["sent_urls"] = {
            url: date for url, date in self.history.get("sent_urls", {}).items()
            if date > cutoff
        }

        # Clean titles
        self.history["sent_titles"] = {
            title: date for title, date in self.history.get("sent_titles", {}).items()
            if date > cutoff
        }

    def is_duplicate(self, article: Article) -> bool:
        """Check if article was already sent."""
        # Check URL
        if article.url in self.history.get("sent_urls", {}):
            return True

        # Check for similar title (normalized)
        normalized_title = self._normalize_title(article.title)
        if normalized_title in self.history.get("sent_titles", {}):
            return True

        return False

    def _normalize_title(self, title: str) -> str:
        """Normalize title for comparison."""
        import re
        # Lowercase, remove punctuation, collapse whitespace
        title = title.lower()
        title = re.sub(r"[^\w\s]", "", title)
        title = re.sub(r"\s+", " ", title).strip()
        return title

    def filter_new_articles(self, articles: list[Article]) -> list[Article]:
        """Filter out articles that have been sent before."""
        self._cleanup_old_entries()

        new_articles = []
        duplicates = 0

        for article in articles:
            if self.is_duplicate(article):
                duplicates += 1
            else:
                new_articles.append(article)

        if duplicates > 0:
            logger.info(f"History filter: removed {duplicates} previously sent articles")

        return new_articles

    def mark_as_sent(self, articles: list[Article]) -> None:
        """Mark articles as sent in history."""
        now = datetime.now().isoformat()

        for article in articles:
            self.history.setdefault("sent_urls", {})[article.url] = now
            normalized_title = self._normalize_title(article.title)
            self.history.setdefault("sent_titles", {})[normalized_title] = now

        self._save_history()
        logger.info(f"Marked {len(articles)} articles as sent")
