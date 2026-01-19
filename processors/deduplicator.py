"""Deduplication of similar news articles."""

import logging
import re
from typing import Optional

from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.metrics.pairwise import cosine_similarity

import config
from fetchers.base import Article

logger = logging.getLogger(__name__)

# French and English stop words combined
STOP_WORDS = [
    # English
    "a", "an", "the", "and", "or", "but", "in", "on", "at", "to", "for", "of", "with",
    "is", "are", "was", "were", "be", "been", "being", "have", "has", "had", "do", "does",
    "did", "will", "would", "could", "should", "may", "might", "must", "shall",
    # French
    "le", "la", "les", "un", "une", "des", "du", "de", "et", "ou", "mais", "dans", "sur",
    "pour", "par", "avec", "est", "sont", "a", "ont", "au", "aux", "ce", "cette", "ces",
    "son", "sa", "ses", "leur", "leurs", "qui", "que", "quoi", "dont", "où", "en", "y",
]


class Deduplicator:
    """Removes duplicate/similar articles using TF-IDF similarity."""

    def __init__(self, threshold: Optional[float] = None):
        # Lower threshold to catch more duplicates (default was 0.7)
        self.threshold = threshold or 0.5
        self.title_threshold = 0.6  # Even lower for title-only comparison
        self.vectorizer = TfidfVectorizer(
            max_features=5000,
            stop_words=STOP_WORDS,
            ngram_range=(1, 2),
        )

    def deduplicate(self, articles: list[Article]) -> list[Article]:
        """Remove duplicate articles based on title + content similarity."""
        if len(articles) <= 1:
            return articles

        # Combine title and text for comparison
        texts = []
        for article in articles:
            combined = f"{article.title} {article.text or ''}"
            texts.append(combined)

        try:
            # Compute TF-IDF vectors
            tfidf_matrix = self.vectorizer.fit_transform(texts)

            # Compute pairwise similarities
            similarity_matrix = cosine_similarity(tfidf_matrix)

            # Find duplicates
            duplicates = set()
            for i in range(len(articles)):
                if i in duplicates:
                    continue

                for j in range(i + 1, len(articles)):
                    if j in duplicates:
                        continue

                    if similarity_matrix[i, j] >= self.threshold:
                        # Keep the article with more content
                        if len(articles[j].text or "") > len(articles[i].text or ""):
                            duplicates.add(i)
                            logger.debug(
                                f"Duplicate: '{articles[i].title[:50]}' similar to '{articles[j].title[:50]}'"
                            )
                            break
                        else:
                            duplicates.add(j)
                            logger.debug(
                                f"Duplicate: '{articles[j].title[:50]}' similar to '{articles[i].title[:50]}'"
                            )

            # Return non-duplicate articles
            unique_articles = [
                article for i, article in enumerate(articles) if i not in duplicates
            ]

            logger.info(
                f"Deduplication: {len(articles)} -> {len(unique_articles)} articles "
                f"({len(duplicates)} duplicates removed)"
            )

            return unique_articles

        except Exception as e:
            logger.error(f"Error during deduplication: {e}")
            return articles

    def deduplicate_by_url(self, articles: list[Article]) -> list[Article]:
        """Remove articles with duplicate URLs."""
        seen_urls = set()
        unique = []

        for article in articles:
            # Normalize URL
            url = article.url.rstrip("/").lower()

            if url not in seen_urls:
                seen_urls.add(url)
                unique.append(article)

        if len(unique) < len(articles):
            logger.info(
                f"URL deduplication: {len(articles)} -> {len(unique)} articles"
            )

        return unique

    def deduplicate_by_title(self, articles: list[Article]) -> list[Article]:
        """Remove articles with very similar titles (catches cross-source duplicates)."""
        if len(articles) <= 1:
            return articles

        # Normalize titles for comparison
        def normalize_title(title: str) -> str:
            # Lowercase, remove punctuation, collapse whitespace
            title = title.lower()
            title = re.sub(r"[^\w\s]", " ", title)
            title = re.sub(r"\s+", " ", title).strip()
            # Remove common prefixes/suffixes
            title = re.sub(r"^(haiti|haïti|ayiti)\s*[:\-]\s*", "", title)
            return title

        normalized = [normalize_title(a.title) for a in articles]

        # Build TF-IDF just on titles
        try:
            title_vectorizer = TfidfVectorizer(
                max_features=1000,
                stop_words=STOP_WORDS,
                ngram_range=(1, 2),
            )
            title_matrix = title_vectorizer.fit_transform(normalized)
            title_similarity = cosine_similarity(title_matrix)

            duplicates = set()
            for i in range(len(articles)):
                if i in duplicates:
                    continue
                for j in range(i + 1, len(articles)):
                    if j in duplicates:
                        continue
                    if title_similarity[i, j] >= self.title_threshold:
                        # Keep the one with more content
                        if len(articles[j].text or "") > len(articles[i].text or ""):
                            duplicates.add(i)
                            logger.debug(
                                f"Title duplicate: '{articles[i].title[:40]}' ~ '{articles[j].title[:40]}'"
                            )
                            break
                        else:
                            duplicates.add(j)
                            logger.debug(
                                f"Title duplicate: '{articles[j].title[:40]}' ~ '{articles[i].title[:40]}'"
                            )

            unique = [a for i, a in enumerate(articles) if i not in duplicates]

            if duplicates:
                logger.info(
                    f"Title deduplication: {len(articles)} -> {len(unique)} articles "
                    f"({len(duplicates)} duplicates removed)"
                )

            return unique

        except Exception as e:
            logger.error(f"Error during title deduplication: {e}")
            return articles
