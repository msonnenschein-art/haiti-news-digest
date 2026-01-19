"""Translation and summarization using Claude API."""

import logging
from typing import Optional

from anthropic import Anthropic

import config
from fetchers.base import Article

logger = logging.getLogger(__name__)


class TranslatorSummarizer:
    """Translates and summarizes articles using Claude API."""

    def __init__(self):
        self.client = Anthropic(api_key=config.ANTHROPIC_API_KEY)
        self.model = "claude-sonnet-4-20250514"

    def process_article(self, article: Article) -> Article:
        """Translate (if needed) and summarize an article."""
        if not article.text and not article.title:
            return article

        content = article.text if article.text else article.title

        try:
            response = self.client.messages.create(
                model=self.model,
                max_tokens=1024,
                messages=[
                    {
                        "role": "user",
                        "content": self._build_prompt(article, content),
                    }
                ],
            )

            result = response.content[0].text
            self._parse_response(article, result)

        except Exception as e:
            logger.error(f"Error processing article '{article.title}': {e}")
            # Fallback: use original content as summary
            article.summary = content[:500] if len(content) > 500 else content
            article.short_summary = content[:200] if len(content) > 200 else content

        return article

    def _build_prompt(self, article: Article, content: str) -> str:
        """Build the prompt for Claude."""
        return f"""You are a news summarizer for a Haiti news brief. Process the following article.

Source: {article.source}
Original Language: {article.language}
Title: {article.title}

Content:
{content[:3000]}

Instructions:
1. If the content is in French or Haitian Creole (Kreyol), translate it to English
2. Write a one-paragraph summary (3-5 sentences) covering the key facts, context, and significance
3. Write a short summary (1-2 sentences) for the "Other Stories" section

Format your response exactly like this:
SUMMARY:
[Your one-paragraph summary here]

SHORT:
[Your 1-2 sentence summary here]"""

    def _parse_response(self, article: Article, response: str) -> None:
        """Parse Claude's response and update the article."""
        lines = response.strip().split("\n")

        summary_lines = []
        short_lines = []
        current_section = None

        for line in lines:
            line_stripped = line.strip()

            if line_stripped.startswith("SUMMARY:"):
                current_section = "summary"
                # Check if content is on same line
                after = line_stripped[8:].strip()
                if after:
                    summary_lines.append(after)
            elif line_stripped.startswith("SHORT:"):
                current_section = "short"
                after = line_stripped[6:].strip()
                if after:
                    short_lines.append(after)
            elif current_section == "summary":
                if line_stripped:
                    summary_lines.append(line_stripped)
            elif current_section == "short":
                if line_stripped:
                    short_lines.append(line_stripped)

        article.summary = " ".join(summary_lines).strip()
        article.short_summary = " ".join(short_lines).strip()

        # Fallbacks
        if not article.summary:
            article.summary = response[:500]
        if not article.short_summary:
            article.short_summary = article.summary[:200]

    def process_batch(self, articles: list[Article]) -> list[Article]:
        """Process multiple articles."""
        processed = []
        for i, article in enumerate(articles):
            logger.info(f"Processing article {i+1}/{len(articles)}: {article.title[:50]}...")
            processed_article = self.process_article(article)
            processed.append(processed_article)
        return processed
