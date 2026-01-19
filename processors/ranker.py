"""Story ranking by importance using Claude API."""

import json
import logging
from typing import Optional

from anthropic import Anthropic

import config
from fetchers.base import Article

logger = logging.getLogger(__name__)


class StoryRanker:
    """Ranks stories by importance using Claude API."""

    def __init__(self):
        self.client = Anthropic(api_key=config.ANTHROPIC_API_KEY)
        self.model = "claude-sonnet-4-20250514"

    def rank_stories(
        self, articles: list[Article], top_n: Optional[int] = None
    ) -> tuple[list[Article], list[Article]]:
        """
        Rank articles and split into top stories and other stories.

        Returns:
            Tuple of (top_stories, other_stories)
        """
        top_n = top_n or config.TOP_STORIES_COUNT

        if len(articles) <= top_n:
            for article in articles:
                article.is_top_story = True
            return articles, []

        try:
            # Build list of stories for Claude to rank
            story_list = []
            for i, article in enumerate(articles):
                story_list.append({
                    "index": i,
                    "title": article.title,
                    "source": article.source,
                    "summary": article.summary[:300] if article.summary else article.title,
                })

            # Ask Claude to rank stories
            ranking = self._get_ranking(story_list, top_n)

            if ranking:
                top_indices = set(ranking[:top_n])
                top_stories = []
                other_stories = []

                for i, article in enumerate(articles):
                    if i in top_indices:
                        article.is_top_story = True
                        top_stories.append(article)
                    else:
                        article.is_top_story = False
                        other_stories.append(article)

                # Sort top stories by ranking order
                index_to_rank = {idx: rank for rank, idx in enumerate(ranking)}
                top_stories.sort(key=lambda a: index_to_rank.get(articles.index(a), 999))

                return top_stories, other_stories

        except Exception as e:
            logger.error(f"Error ranking stories: {e}")

        # Fallback: simple split
        logger.warning("Using fallback ranking (first N articles)")
        for i, article in enumerate(articles):
            article.is_top_story = i < top_n
        return articles[:top_n], articles[top_n:]

    def _get_ranking(self, story_list: list[dict], top_n: int) -> Optional[list[int]]:
        """Get ranking from Claude API."""
        prompt = self._build_ranking_prompt(story_list, top_n)

        response = self.client.messages.create(
            model=self.model,
            max_tokens=1024,
            messages=[
                {"role": "user", "content": prompt}
            ],
        )

        result = response.content[0].text
        return self._parse_ranking(result)

    def _build_ranking_prompt(self, story_list: list[dict], top_n: int) -> str:
        """Build the ranking prompt."""
        stories_text = "\n".join(
            f"{s['index']}. [{s['source']}] {s['title']}\n   {s['summary']}"
            for s in story_list
        )

        return f"""You are a news editor selecting the most important stories about Haiti for a daily briefing.

Rank the following {len(story_list)} stories by importance. Consider:
- Impact on Haiti and its people
- Timeliness and breaking news value
- Significance for international readers
- Political, economic, humanitarian, and security implications

Stories:
{stories_text}

Select the {top_n} most important stories and return their indices in order of importance.

Return ONLY a JSON array of indices, like: [5, 12, 3, 8, 1, 15, 7, 9, 2, 11]

JSON array:"""

    def _parse_ranking(self, response: str) -> Optional[list[int]]:
        """Parse ranking from Claude's response."""
        # Find JSON array in response
        response = response.strip()

        # Try to find array brackets
        start = response.find("[")
        end = response.rfind("]") + 1

        if start >= 0 and end > start:
            try:
                array_str = response[start:end]
                ranking = json.loads(array_str)

                if isinstance(ranking, list) and all(isinstance(x, int) for x in ranking):
                    return ranking
            except json.JSONDecodeError:
                pass

        logger.warning(f"Could not parse ranking from response: {response[:200]}")
        return None
