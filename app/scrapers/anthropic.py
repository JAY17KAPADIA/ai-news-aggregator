from datetime import datetime, timedelta, timezone
from typing import List, Optional
import feedparser
import requests
from bs4 import BeautifulSoup
from pydantic import BaseModel


class AnthropicArticle(BaseModel):
    title: str
    description: str
    url: str
    guid: str
    published_at: datetime
    category: Optional[str] = None


class AnthropicScraper:
    def __init__(self):
        self.rss_urls = [
            "https://raw.githubusercontent.com/Olshansk/rss-feeds/main/feeds/feed_anthropic_news.xml",
            "https://raw.githubusercontent.com/Olshansk/rss-feeds/main/feeds/feed_anthropic_research.xml",
            "https://raw.githubusercontent.com/Olshansk/rss-feeds/main/feeds/feed_anthropic_engineering.xml",
        ]

    def get_articles(self, hours: int = 24) -> List[AnthropicArticle]:
        now = datetime.now(timezone.utc)
        cutoff_time = now - timedelta(hours=hours)
        articles = []
        seen_guids = set()

        for rss_url in self.rss_urls:
            feed = feedparser.parse(rss_url)
            if not feed.entries:
                continue

            for entry in feed.entries:
                published_parsed = getattr(entry, "published_parsed", None)
                if not published_parsed:
                    continue

                published_time = datetime(*published_parsed[:6], tzinfo=timezone.utc)
                if published_time >= cutoff_time:
                    guid = entry.get("id", entry.get("link", ""))
                    if guid in seen_guids:
                        continue

                    seen_guids.add(guid)
                    articles.append(
                        AnthropicArticle(
                            title=entry.get("title", ""),
                            description=entry.get("summary", ""),
                            url=entry.get("link", ""),
                            guid=guid,
                            published_at=published_time,
                            category=entry.get("tags", [{}])[0].get("term")
                            if entry.get("tags")
                            else None,
                        )
                    )

        return articles

    def url_to_markdown(self, url: str) -> str:
        """
        Converts a URL to simple markdown text.
        """
        try:
            resp = requests.get(url, timeout=10)
            resp.raise_for_status()
            soup = BeautifulSoup(resp.text, "html.parser")
            # Extract main content: just get all paragraphs
            paragraphs = soup.find_all("p")
            markdown_text = "\n\n".join([p.get_text() for p in paragraphs])
            return markdown_text[:5000]  # limit length if too big
        except Exception as e:
            print(f"Failed to fetch markdown for {url}: {e}")
            return ""


if __name__ == "__main__":
    scraper = AnthropicScraper()
    articles = scraper.get_articles(hours=100)

    for article in articles:
        print(article.title)
        print(scraper.url_to_markdown(article.url)[:400], "...")
