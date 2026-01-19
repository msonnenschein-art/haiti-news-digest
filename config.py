"""
Haiti Daily News Brief - Configuration

Set the following environment variables before running:
- ANTHROPIC_API_KEY: Your Anthropic API key
- GMAIL_ADDRESS: Your Gmail address
- GMAIL_APP_PASSWORD: Gmail App Password (not regular password)
- RECIPIENT_EMAIL: (optional) Defaults to GMAIL_ADDRESS
"""

import os
from dotenv import load_dotenv

load_dotenv()

# API Keys and Credentials
ANTHROPIC_API_KEY = os.getenv("ANTHROPIC_API_KEY")
GMAIL_ADDRESS = os.getenv("GMAIL_ADDRESS")
GMAIL_APP_PASSWORD = os.getenv("GMAIL_APP_PASSWORD")
RECIPIENT_EMAIL = os.getenv("RECIPIENT_EMAIL", GMAIL_ADDRESS)

# Number of top stories for main section
TOP_STORIES_COUNT = 10

# Similarity threshold for deduplication (0.0 to 1.0)
DEDUP_SIMILARITY_THRESHOLD = 0.7

# Request settings
REQUEST_TIMEOUT = 30  # seconds
REQUEST_DELAY = 1.0   # seconds between requests to same domain

# User agent for web requests
USER_AGENT = (
    "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) "
    "AppleWebKit/537.36 (KHTML, like Gecko) "
    "Chrome/120.0.0.0 Safari/537.36"
)

# ============================================================================
# NEWS SOURCES
# ============================================================================

HAITIAN_NEWS_SOURCES = {
    "Le Nouvelliste": {
        "url": "https://lenouvelliste.com",
        "language": "french",
        "type": "scrape",
    },
    "Haiti 24": {
        "url": "https://haiti24.net",
        "language": "french",
        "type": "scrape",
    },
    "Gazette Haiti": {
        "url": "https://gazettehaiti.com",
        "language": "french",
        "type": "scrape",
    },
    "Juno 7": {
        "url": "https://juno7.ht",
        "language": "french",
        "type": "scrape",
    },
    "Loop Caribbean - Haiti": {
        "rss": "https://news.google.com/rss/search?q=haiti+site:loopnews.com&hl=en-US&gl=US&ceid=US:en",
        "language": "english",
        "type": "rss",
    },
    "AyiboPost": {
        "rss": "https://ayibopost.com/feed/",
        "language": "french",
        "type": "rss",
    },
    "Haiti Liberte": {
        "url": "https://haitiliberte.com",
        "language": "french",
        "type": "scrape",
    },
    "Haiti Libre": {
        "rss": "https://www.haitilibre.com/rss-flash.xml",
        "language": "french",
        "type": "rss",
    },
    "Hebdo24": {
        "url": "https://hebdo24.com/en/",
        "language": "english",
        "type": "scrape",
    },
    "Haiti Progres": {
        "url": "https://haitiprogres.com",
        "language": "french",
        "type": "scrape",
    },
    "Haiti en Marche": {
        "url": "https://www.haitienmarche.com",
        "language": "french",
        "type": "scrape",
    },
    "Haiti Observateur": {
        "url": "https://www.haiti-observateur.ca",
        "language": "french",
        "type": "scrape",
    },
}

RADIO_STATION_SOURCES = {
    "Radio Metropole": {
        "url": "https://metropole.ht",
        "language": "french",
        "type": "scrape",
    },
    "Radio Kiskeya": {
        "url": "https://radiokiskeya.com",
        "language": "french",
        "type": "scrape",
    },
    "Radio Caraibes": {
        "url": "https://radiotelevisioncaraibes.com",
        "language": "french",
        "type": "scrape",
    },
    "Signal FM": {
        "url": "https://signalfmhaiti.com",
        "language": "french",
        "type": "scrape",
    },
    "Radio Mega": {
        "url": "https://radiomegahaiti.com",
        "language": "french",
        "type": "scrape",
    },
}

INTERNATIONAL_SOURCES = {
    "AP News - Haiti": {
        "url": "https://apnews.com/hub/haiti",
        "language": "english",
        "type": "scrape",
    },
    "Reuters - Haiti": {
        "rss": "https://news.google.com/rss/search?q=haiti+site:reuters.com&hl=en-US&gl=US&ceid=US:en",
        "language": "english",
        "type": "rss",
    },
    "Miami Herald - Haiti": {
        "rss": "https://news.google.com/rss/search?q=haiti+site:miamiherald.com&hl=en-US&gl=US&ceid=US:en",
        "language": "english",
        "type": "rss",
    },
    "New York Times - Haiti": {
        "rss": "https://news.google.com/rss/search?q=haiti+site:nytimes.com&hl=en-US&gl=US&ceid=US:en",
        "language": "english",
        "type": "rss",
    },
    "Washington Post - Haiti": {
        "rss": "https://news.google.com/rss/search?q=haiti+site:washingtonpost.com&hl=en-US&gl=US&ceid=US:en",
        "language": "english",
        "type": "rss",
    },
    "CNN - Haiti": {
        "rss": "https://news.google.com/rss/search?q=haiti+site:cnn.com&hl=en-US&gl=US&ceid=US:en",
        "language": "english",
        "type": "rss",
    },
}

GOOGLE_NEWS_CONFIG = {
    "search_query": "Haiti news",
    "language": "en",
    "region": "US",
    "max_results": 20,
}

# All sources combined
ALL_SOURCES = {
    **HAITIAN_NEWS_SOURCES,
    **RADIO_STATION_SOURCES,
    **INTERNATIONAL_SOURCES,
}
