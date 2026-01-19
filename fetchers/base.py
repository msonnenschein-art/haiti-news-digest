"""Base fetcher class for news sources."""

import logging
import re
import time
from abc import ABC, abstractmethod
from dataclasses import dataclass, field
from datetime import datetime, timedelta
from typing import Optional
from urllib.parse import urlparse

import requests
from bs4 import BeautifulSoup
from dateutil import parser as date_parser

import config

logger = logging.getLogger(__name__)


@dataclass
class Article:
    """Represents a news article."""

    title: str
    url: str
    source: str
    language: str
    text: str = ""
    summary: str = ""
    short_summary: str = ""
    published_date: Optional[datetime] = None
    fetched_at: datetime = field(default_factory=datetime.now)
    is_top_story: bool = False

    def __hash__(self):
        return hash(self.url)

    def __eq__(self, other):
        if isinstance(other, Article):
            return self.url == other.url
        return False


class BaseFetcher(ABC):
    """Abstract base class for news fetchers."""

    def __init__(self):
        self.session = requests.Session()
        self.session.headers.update({
            "User-Agent": config.USER_AGENT,
            "Accept": "text/html,application/xhtml+xml,application/xml;q=0.9,*/*;q=0.8",
            "Accept-Language": "en-US,en;q=0.5,fr;q=0.3",
        })
        self._last_request_time: dict[str, float] = {}

    def _rate_limit(self, url: str) -> None:
        """Apply rate limiting per domain."""
        domain = urlparse(url).netloc
        now = time.time()

        if domain in self._last_request_time:
            elapsed = now - self._last_request_time[domain]
            if elapsed < config.REQUEST_DELAY:
                time.sleep(config.REQUEST_DELAY - elapsed)

        self._last_request_time[domain] = time.time()

    def fetch_page(self, url: str) -> Optional[BeautifulSoup]:
        """Fetch a page and return parsed BeautifulSoup object."""
        self._rate_limit(url)

        try:
            response = self.session.get(url, timeout=config.REQUEST_TIMEOUT)
            response.raise_for_status()
            return BeautifulSoup(response.content, "lxml")
        except requests.RequestException as e:
            logger.warning(f"Failed to fetch {url}: {e}")
            return None

    def fetch_text(self, url: str) -> Optional[str]:
        """Fetch raw text content from a URL."""
        self._rate_limit(url)

        try:
            response = self.session.get(url, timeout=config.REQUEST_TIMEOUT)
            response.raise_for_status()
            return response.text
        except requests.RequestException as e:
            logger.warning(f"Failed to fetch {url}: {e}")
            return None

    def extract_article_text(self, soup: BeautifulSoup) -> str:
        """Extract main article text from parsed HTML."""
        # Remove script and style elements
        for element in soup(["script", "style", "nav", "header", "footer", "aside"]):
            element.decompose()

        # Remove form elements and their labels
        for element in soup(["form", "input", "select", "button", "label"]):
            element.decompose()

        # Try common article containers
        article_selectors = [
            "article",
            ".article-content",
            ".entry-content",
            ".post-content",
            ".article-body",
            ".story-body",
            ".content-body",
            "main",
        ]

        for selector in article_selectors:
            content = soup.select_one(selector)
            if content:
                paragraphs = content.find_all("p")
                if paragraphs:
                    text = " ".join(p.get_text(strip=True) for p in paragraphs)
                    text = self._clean_article_text(text)
                    if len(text) > 200:  # Minimum content threshold
                        return text

        # Fallback: get all paragraphs
        paragraphs = soup.find_all("p")
        text = " ".join(p.get_text(strip=True) for p in paragraphs)
        return self._clean_article_text(text)

    def _clean_article_text(self, text: str) -> str:
        """Clean extracted text by removing common junk patterns."""
        import re

        # Patterns to remove (form placeholders, newsletter signups, etc.)
        junk_patterns = [
            r"✖\s*Nom\s+Prénom\s+E-mail\s+Genre\s+Pays\s*",
            r"Nom\s+Prénom\s+E-mail\s+Genre\s+Pays\s*",
            r"Newsletter\s+inscription",
            r"Abonnez-vous\s+à\s+notre\s+newsletter",
            r"Subscribe\s+to\s+our\s+newsletter",
            r"Votre\s+adresse\s+e-mail",
            r"Your\s+email\s+address",
        ]

        for pattern in junk_patterns:
            text = re.sub(pattern, "", text, flags=re.IGNORECASE)

        # Clean up extra whitespace
        text = re.sub(r"\s+", " ", text).strip()

        return text

    @abstractmethod
    def fetch_headlines(self) -> list[Article]:
        """Fetch headlines from the source. Must be implemented by subclasses."""
        pass

    def fetch_article_content(self, article: Article) -> Article:
        """Fetch full content for an article."""
        if article.text:
            return article

        soup = self.fetch_page(article.url)
        if soup:
            article.text = self.extract_article_text(soup)
            # Try to extract date if not already set
            if not article.published_date:
                article.published_date = self._extract_date(soup)

        return article

    def _extract_date(self, soup: BeautifulSoup) -> Optional[datetime]:
        """Try to extract publication date from article page."""
        def is_plausible_date(dt: datetime) -> bool:
            """Check if date is plausible (not in future, not before 2020)."""
            if dt.tzinfo:
                dt = dt.replace(tzinfo=None)
            now = datetime.now()
            # Reject dates more than 1 day in the future or before 2020
            return dt <= now + timedelta(days=1) and dt.year >= 2020

        # Try meta tags first (most reliable)
        meta_selectors = [
            'meta[property="article:published_time"]',
            'meta[name="pubdate"]',
            'meta[name="publishdate"]',
            'meta[name="date"]',
            'meta[property="og:published_time"]',
        ]

        for selector in meta_selectors:
            meta = soup.select_one(selector)
            if meta and meta.get("content"):
                try:
                    parsed = date_parser.parse(meta["content"])
                    if is_plausible_date(parsed):
                        return parsed
                except (ValueError, TypeError):
                    continue

        # Try time elements
        time_elem = soup.find("time", datetime=True)
        if time_elem:
            try:
                parsed = date_parser.parse(time_elem["datetime"])
                if is_plausible_date(parsed):
                    return parsed
            except (ValueError, TypeError):
                pass

        # Try common date class patterns
        date_selectors = [
            ".post-date",
            ".entry-date",
            ".article-date",
            ".published",
        ]

        for selector in date_selectors:
            elem = soup.select_one(selector)
            if elem:
                text = elem.get_text(strip=True)
                try:
                    parsed = date_parser.parse(text, fuzzy=True)
                    if is_plausible_date(parsed):
                        return parsed
                except (ValueError, TypeError):
                    continue

        # No valid date found
        return None

    def is_haiti_relevant(self, article: Article) -> bool:
        """Check if article is actually about Haiti (not just international news from Haitian sources)."""
        # Keywords that indicate Haiti-related content
        haiti_keywords = [
            "haiti", "haïti", "haitian", "haïtien", "haïtienne", "haitien", "haitienne",
            "port-au-prince", "portauprince", "cap-haïtien", "cap-haitien", "gonaïves",
            "pétion-ville", "petionville", "jacmel", "les cayes", "carrefour",
            "delmas", "croix-des-bouquets", "artibonite", "ayiti",
            # Haitian political/institutional terms
            "pnh", "cpt", "conseil présidentiel", "mmas", "minustah", "binuh",
            # Common Haitian Creole words in news
            "ayisyen", "lapolis", "gang", "kidnapping", "insécurité", "insecurite",
        ]

        # Keywords that indicate non-Haiti international news
        non_haiti_keywords = [
            "venezuela", "vénézuéla", "maduro", "caracas",
            "greenland", "groenland", "danemark", "denmark",
            "iran", "téhéran", "tehran",
            "ukraine", "russia", "russie", "moscow", "moscou", "putin", "poutine",
            "israel", "israël", "gaza", "palestine", "netanyahu",
            "china", "chine", "beijing", "pékin", "xi jinping",
            "north korea", "corée du nord", "pyongyang", "kim jong",
            "syria", "syrie", "damas", "assad",
            "cuba", "la havane", "havana",
            "afghanistan", "kabul", "kaboul", "taliban",
            "iraq", "irak", "baghdad", "bagdad",
            "taiwan", "taïwan",
            "qatar", "saudi", "saoudite", "riyadh", "riyad",
        ]

        title_lower = article.title.lower()
        content = f"{article.title} {article.text}".lower()

        # FIRST: Check if TITLE starts with or prominently features a non-Haiti country
        # These are clearly international news articles, filter them out
        title_has_non_haiti = any(kw in title_lower for kw in non_haiti_keywords)
        title_has_haiti = any(kw in title_lower for kw in haiti_keywords)

        # If title prominently features non-Haiti country and doesn't mention Haiti, filter out
        if title_has_non_haiti and not title_has_haiti:
            return False

        # Check full content for Haiti keywords
        has_haiti_keyword = any(kw in content for kw in haiti_keywords)

        if has_haiti_keyword:
            return True

        # If no Haiti keyword, check if it's clearly about another country
        has_non_haiti_keyword = any(kw in content for kw in non_haiti_keywords)

        if has_non_haiti_keyword:
            return False

        # For articles from Haitian sources without clear indicators,
        # allow through (assume they're about Haiti if from Haitian source)
        haitian_sources = [
            "le nouvelliste", "haiti 24", "gazette haiti", "ayibopost", "juno 7",
            "haiti liberte", "haiti libre", "radio metropole", "radio kiskeya",
            "signal fm", "radio caraibes", "radio mega", "hebdo24", "haiti progres",
            "haiti en marche", "haiti observateur", "loop caribbean"
        ]

        source_lower = article.source.lower()
        is_haitian_source = any(s in source_lower for s in haitian_sources)

        if is_haitian_source:
            return True

        # For international sources, require Haiti keyword
        return False

    def is_article_fresh(self, article: Article, max_age_days: int = 3) -> bool:
        """Check if article is fresh enough to include (based on calendar days)."""
        # Filter out junk/generic titles
        junk_titles = [
            "actualités", "international", "marchés & indicateurs", "marchés indicateurs",
            "politique", "économie", "sports", "culture", "social", "santé",
            "accueil", "home", "news", "latest"
        ]
        title_lower = article.title.lower().strip()
        if title_lower in junk_titles or len(article.title) < 15:
            return False

        if not article.published_date:
            # For homepage scraped articles without dates, allow through
            # but they'll be ranked lower if they have no content
            # Exception: if URL has old date patterns, exclude
            url_lower = article.url.lower()
            # Check for old year patterns in URL (2024 or earlier)
            old_years = ["2024", "2023", "2022", "2021", "2020"]
            for year in old_years:
                if f"/{year}/" in url_lower or f"-{year}-" in url_lower or f"_{year}_" in url_lower:
                    return False
            return True

        pub_date = article.published_date

        # Handle timezone-aware vs naive datetime comparison
        if pub_date.tzinfo is not None:
            pub_date = pub_date.replace(tzinfo=None)

        # Use calendar days, not 24-hour windows
        # max_age_days=3 means today, yesterday, and day before
        today = datetime.now().date()
        article_date = pub_date.date()
        days_old = (today - article_date).days

        return days_old < max_age_days
