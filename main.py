#!/usr/bin/env python3
"""
Haiti Daily News Brief - Main Entry Point

Aggregates news from multiple Haitian and international sources,
translates and summarizes content, and sends a daily email brief.

Usage:
    python main.py           # Run full pipeline and send email
    python main.py --test    # Send test email only
    python main.py --dry-run # Run pipeline but don't send email
    python main.py --fetch-only # Only fetch headlines (no translation/email)
"""

import argparse
import logging
import sys
from datetime import datetime

import config
from fetchers import (
    HaitianNewsFetcher,
    InternationalFetcher,
    GoogleNewsFetcher,
    RadioStationFetcher,
)
from processors import TranslatorSummarizer, Deduplicator, StoryRanker, HistoryTracker
from email_builder import EmailFormatter, GmailSender

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s - %(name)s - %(levelname)s - %(message)s",
    handlers=[
        logging.StreamHandler(sys.stdout),
        logging.FileHandler(
            f"{config.__file__.rsplit('/', 1)[0]}/news_brief.log",
            encoding="utf-8",
        ),
    ],
)
logger = logging.getLogger(__name__)


def validate_config() -> bool:
    """Validate required configuration."""
    errors = []

    if not config.ANTHROPIC_API_KEY:
        errors.append("ANTHROPIC_API_KEY not set")
    if not config.GMAIL_ADDRESS:
        errors.append("GMAIL_ADDRESS not set")
    if not config.GMAIL_APP_PASSWORD:
        errors.append("GMAIL_APP_PASSWORD not set")

    if errors:
        logger.error("Configuration errors:")
        for error in errors:
            logger.error(f"  - {error}")
        logger.error(
            "\nSet these environment variables or create a .env file in the project directory."
        )
        return False

    return True


def fetch_all_articles():
    """Fetch articles from all sources."""
    all_articles = []

    fetchers = [
        ("Haitian News", HaitianNewsFetcher()),
        ("Radio Stations", RadioStationFetcher()),
        ("International", InternationalFetcher()),
        ("Google News", GoogleNewsFetcher()),
    ]

    for name, fetcher in fetchers:
        logger.info(f"Fetching from {name}...")
        try:
            articles = fetcher.fetch_headlines()
            all_articles.extend(articles)
            logger.info(f"  Got {len(articles)} articles from {name}")
        except Exception as e:
            logger.error(f"  Error fetching from {name}: {e}")

    logger.info(f"Total articles fetched: {len(all_articles)}")
    return all_articles


def save_prefilter_list(articles, filename="prefilter_articles.txt"):
    """Save all articles before filtering to a file for review."""
    output_path = f"{config.__file__.rsplit('/', 1)[0]}/{filename}"

    # Group by source
    by_source = {}
    for article in articles:
        source = article.source
        if source not in by_source:
            by_source[source] = []
        by_source[source].append(article)

    with open(output_path, "w", encoding="utf-8") as f:
        f.write(f"PRE-FILTER ARTICLE LIST - {datetime.now().strftime('%Y-%m-%d %H:%M')}\n")
        f.write(f"Total articles: {len(articles)}\n")
        f.write("=" * 80 + "\n\n")

        for source in sorted(by_source.keys()):
            source_articles = by_source[source]
            f.write(f"\n{'='*60}\n")
            f.write(f"{source} ({len(source_articles)} articles)\n")
            f.write(f"{'='*60}\n\n")

            for i, article in enumerate(source_articles, 1):
                date_str = article.published_date.strftime('%Y-%m-%d') if article.published_date else 'NO DATE'
                f.write(f"{i}. [{date_str}] {article.title}\n")
                f.write(f"   URL: {article.url}\n\n")

    logger.info(f"Pre-filter article list saved to: {output_path}")
    return output_path


def fetch_article_content(articles, max_articles=80):
    """Fetch full content for articles."""
    logger.info(f"Fetching content for up to {max_articles} articles...")

    fetcher = HaitianNewsFetcher()  # Use base fetcher for content
    articles_with_content = []

    for i, article in enumerate(articles[:max_articles]):
        try:
            article = fetcher.fetch_article_content(article)
            articles_with_content.append(article)
            if (i + 1) % 10 == 0:
                logger.info(f"  Fetched content for {i + 1}/{min(len(articles), max_articles)} articles")
        except Exception as e:
            logger.warning(f"  Error fetching content for '{article.title[:30]}...': {e}")
            articles_with_content.append(article)  # Keep article even without full content

    return articles_with_content


def run_pipeline(dry_run=False, fetch_only=False):
    """Run the full news brief pipeline."""
    start_time = datetime.now()
    logger.info(f"Starting Haiti Daily News Brief pipeline at {start_time}")

    # Initialize history tracker
    history = HistoryTracker()

    # Step 1: Fetch headlines
    articles = fetch_all_articles()

    if not articles:
        logger.error("No articles fetched. Exiting.")
        return False

    # Step 2: Deduplicate by URL first
    deduplicator = Deduplicator()
    articles = deduplicator.deduplicate_by_url(articles)

    # Step 3: Filter out previously sent articles
    articles = history.filter_new_articles(articles)
    logger.info(f"After history filter: {len(articles)} new articles")

    if not articles:
        logger.info("No new articles to send today.")
        return True

    if fetch_only:
        logger.info("\n=== FETCH ONLY MODE ===")
        for i, article in enumerate(articles[:20], 1):
            logger.info(f"{i}. [{article.source}] {article.title}")
        return True

    # Step 4: Fetch article content (also extracts dates)
    articles = fetch_article_content(articles)

    # Save pre-filter list for review
    save_prefilter_list(articles)

    # Step 5: Filter out stale articles (older than 2 calendar days = today + yesterday)
    fetcher = HaitianNewsFetcher()
    fresh_articles = [a for a in articles if fetcher.is_article_fresh(a, max_age_days=2)]
    stale_count = len(articles) - len(fresh_articles)
    if stale_count > 0:
        logger.info(f"Freshness filter: removed {stale_count} articles older than 2 days")
    articles = fresh_articles

    if not articles:
        logger.info("No fresh articles to send today.")
        return True

    # Step 5b: Filter out non-Haiti related articles
    haiti_relevant = [a for a in articles if fetcher.is_haiti_relevant(a)]
    irrelevant_count = len(articles) - len(haiti_relevant)
    if irrelevant_count > 0:
        logger.info(f"Haiti-relevance filter: removed {irrelevant_count} non-Haiti articles")
    articles = haiti_relevant

    if not articles:
        logger.info("No Haiti-relevant articles to send today.")
        return True

    # Step 6: Deduplicate by title similarity (catches cross-source duplicates)
    articles = deduplicator.deduplicate_by_title(articles)

    # Step 7: Deduplicate by content similarity
    articles = deduplicator.deduplicate(articles)

    # Step 7: Translate and summarize
    logger.info("Translating and summarizing articles...")
    translator = TranslatorSummarizer()
    articles = translator.process_batch(articles)

    # Step 8: Rank stories
    logger.info("Ranking stories by importance...")
    ranker = StoryRanker()
    top_stories, other_stories = ranker.rank_stories(articles)

    logger.info(f"Selected {len(top_stories)} top stories and {len(other_stories)} other stories")

    # Step 9: Format email
    logger.info("Formatting email...")
    formatter = EmailFormatter()
    html_content, plain_content = formatter.format_brief(top_stories, other_stories)

    if dry_run:
        logger.info("\n=== DRY RUN - Email not sent ===")
        logger.info("\nTop Stories:")
        for i, article in enumerate(top_stories, 1):
            logger.info(f"  {i}. {article.title}")

        logger.info("\nOther Stories:")
        for article in other_stories[:10]:
            logger.info(f"  - {article.title}")

        # Save to file for inspection
        output_file = f"{config.__file__.rsplit('/', 1)[0]}/preview.html"
        with open(output_file, "w", encoding="utf-8") as f:
            f.write(html_content)
        logger.info(f"\nPreview saved to: {output_file}")

        # Mark as sent even in dry-run so next run shows different articles
        all_articles = top_stories + other_stories
        history.mark_as_sent(all_articles)

        return True

    # Step 10: Send email
    logger.info("Sending email...")
    sender = GmailSender()
    success = sender.send(html_content, plain_content)

    # Mark articles as sent if email was successful
    if success:
        all_articles = top_stories + other_stories
        history.mark_as_sent(all_articles)

    elapsed = datetime.now() - start_time
    logger.info(f"Pipeline completed in {elapsed}")

    return success


def send_test_email():
    """Send a test email to verify configuration."""
    if not validate_config():
        return False

    logger.info("Sending test email...")
    sender = GmailSender()
    return sender.send_test()


def main():
    """Main entry point."""
    parser = argparse.ArgumentParser(
        description="Haiti Daily News Brief - Automated news aggregation and email"
    )
    parser.add_argument(
        "--test",
        action="store_true",
        help="Send a test email to verify configuration",
    )
    parser.add_argument(
        "--dry-run",
        action="store_true",
        help="Run pipeline but don't send email",
    )
    parser.add_argument(
        "--fetch-only",
        action="store_true",
        help="Only fetch headlines (no translation or email)",
    )

    args = parser.parse_args()

    if args.test:
        if not validate_config():
            sys.exit(1)
        success = send_test_email()
        sys.exit(0 if success else 1)

    if args.fetch_only:
        success = run_pipeline(fetch_only=True)
        sys.exit(0 if success else 1)

    if not validate_config():
        sys.exit(1)

    success = run_pipeline(dry_run=args.dry_run)
    sys.exit(0 if success else 1)


if __name__ == "__main__":
    main()
