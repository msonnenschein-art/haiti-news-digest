"""HTML email formatter for news brief."""

from datetime import datetime
from html import escape

from fetchers.base import Article


class EmailFormatter:
    """Formats articles into HTML email."""

    def format_brief(
        self,
        top_stories: list[Article],
        other_stories: list[Article],
        date: datetime = None,
    ) -> tuple[str, str]:
        """
        Format the news brief as HTML and plain text.

        Returns:
            Tuple of (html_content, plain_text_content)
        """
        date = date or datetime.now()
        date_str = date.strftime("%B %d, %Y")

        html = self._build_html(top_stories, other_stories, date_str)
        plain = self._build_plain_text(top_stories, other_stories, date_str)

        return html, plain

    def _build_html(
        self,
        top_stories: list[Article],
        other_stories: list[Article],
        date_str: str,
    ) -> str:
        """Build HTML email content."""
        top_stories_html = ""
        for i, article in enumerate(top_stories, 1):
            top_stories_html += f"""
            <div style="margin-bottom: 24px; padding-bottom: 20px; border-bottom: 1px solid #e0e0e0;">
                <h2 style="margin: 0 0 8px 0; font-size: 18px;">
                    <a href="{escape(article.url)}" style="color: #1a73e8; text-decoration: none;">
                        {i}. {escape(article.title)}
                    </a>
                </h2>
                <p style="margin: 0 0 12px 0; font-size: 13px; color: #666;">
                    Source: {escape(article.source)} | Original: {escape(article.language.title())}
                </p>
                <p style="margin: 0; font-size: 15px; line-height: 1.6; color: #333;">
                    {escape(article.summary)}
                </p>
            </div>
            """

        other_stories_html = ""
        for article in other_stories:
            summary = article.short_summary or article.summary[:150]
            other_stories_html += f"""
            <li style="margin-bottom: 12px;">
                <a href="{escape(article.url)}" style="color: #1a73e8; text-decoration: none; font-weight: 500;">
                    {escape(article.title)}
                </a>
                <span style="color: #666;"> - {escape(summary)}</span>
                <span style="color: #888; font-size: 12px;"> ({escape(article.source)})</span>
            </li>
            """

        return f"""
<!DOCTYPE html>
<html>
<head>
    <meta charset="utf-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
</head>
<body style="font-family: -apple-system, BlinkMacSystemFont, 'Segoe UI', Roboto, sans-serif; max-width: 700px; margin: 0 auto; padding: 20px; background-color: #f5f5f5;">
    <div style="background-color: white; padding: 30px; border-radius: 8px; box-shadow: 0 2px 4px rgba(0,0,0,0.1);">

        <!-- Header -->
        <div style="text-align: center; margin-bottom: 30px; padding-bottom: 20px; border-bottom: 2px solid #1a73e8;">
            <h1 style="margin: 0 0 8px 0; font-size: 28px; color: #333;">
                HAITI DAILY NEWS BRIEF
            </h1>
            <p style="margin: 0; font-size: 16px; color: #666;">
                {date_str}
            </p>
        </div>

        <!-- Top Stories -->
        <div style="margin-bottom: 30px;">
            <h2 style="font-size: 20px; color: #333; margin-bottom: 20px; padding-bottom: 10px; border-bottom: 1px solid #e0e0e0;">
                TOP STORIES
            </h2>
            {top_stories_html}
        </div>

        <!-- Other Stories -->
        {f'''
        <div style="margin-bottom: 20px;">
            <h2 style="font-size: 18px; color: #333; margin-bottom: 16px; padding-bottom: 10px; border-bottom: 1px solid #e0e0e0;">
                OTHER STORIES
            </h2>
            <ul style="margin: 0; padding-left: 20px; font-size: 14px; line-height: 1.5;">
                {other_stories_html}
            </ul>
        </div>
        ''' if other_stories else ''}

        <!-- Footer -->
        <div style="margin-top: 30px; padding-top: 20px; border-top: 1px solid #e0e0e0; text-align: center; font-size: 12px; color: #888;">
            <p style="margin: 0;">
                This brief was automatically generated. Sources include Le Nouvelliste, Haiti Libre,
                Loop Haiti, Miami Herald, and other Haitian and international news outlets.
            </p>
        </div>

    </div>
</body>
</html>
"""

    def _build_plain_text(
        self,
        top_stories: list[Article],
        other_stories: list[Article],
        date_str: str,
    ) -> str:
        """Build plain text email content."""
        lines = [
            "=" * 60,
            f"        HAITI DAILY NEWS BRIEF - {date_str}",
            "=" * 60,
            "",
            "TOP STORIES",
            "-" * 60,
            "",
        ]

        for i, article in enumerate(top_stories, 1):
            lines.extend([
                f"{i}. {article.title}",
                f"   Source: {article.source} | Original: {article.language.title()}",
                f"   Link: {article.url}",
                "",
                f"   {article.summary}",
                "",
            ])

        if other_stories:
            lines.extend([
                "-" * 60,
                "OTHER STORIES",
                "-" * 60,
                "",
            ])

            for article in other_stories:
                summary = article.short_summary or article.summary[:150]
                lines.extend([
                    f"* {article.title}",
                    f"  {summary}",
                    f"  Link: {article.url} ({article.source})",
                    "",
                ])

        lines.extend([
            "-" * 60,
            "This brief was automatically generated.",
            "",
        ])

        return "\n".join(lines)
