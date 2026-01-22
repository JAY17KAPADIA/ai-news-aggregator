import logging
from typing import List
from .config import YOUTUBE_CHANNELS
from .scrapers.youtube import YouTubeScraper, ChannelVideo
from .scrapers.openai_scraper import OpenAIScraper, OpenAIArticle
from .scrapers.anthropic import AnthropicScraper, AnthropicArticle
from .database.repository import Repository

# -----------------------------
# Configure logging
# -----------------------------
logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s - %(levelname)s - %(message)s",
    datefmt="%Y-%m-%d %H:%M:%S",
)
logger = logging.getLogger(__name__)


def run_scrapers(hours: int = 24) -> dict:
    logger.info(f"Starting scraping for the last {hours} hours...")
    
    youtube_scraper = YouTubeScraper()
    openai_scraper = OpenAIScraper()
    anthropic_scraper = AnthropicScraper()
    repo = Repository()

    youtube_videos: List[ChannelVideo] = []
    video_dicts: List[dict] = []

    # -----------------------------
    # Scrape YouTube channels
    # -----------------------------
    for channel_id in YOUTUBE_CHANNELS:
        try:
            videos = youtube_scraper.get_latest_videos(channel_id, hours=hours) or []
            youtube_videos.extend(videos)

            video_dicts.extend([
                {
                    "video_id": getattr(v, "video_id", ""),
                    "title": getattr(v, "title", ""),
                    "url": getattr(v, "url", ""),
                    "channel_id": channel_id,
                    "published_at": getattr(v, "published_at", None),
                    "description": getattr(v, "description", ""),
                    "transcript": getattr(v, "transcript", None),
                }
                for v in videos
            ])
            logger.info(f"✓ Fetched {len(videos)} videos from channel {channel_id}")
        except Exception as e:
            logger.error(f"✗ Failed to fetch videos from channel {channel_id}: {e}", exc_info=True)

    # Insert YouTube videos into DB
    if video_dicts:
        try:
            repo.bulk_create_youtube_videos(video_dicts)
            logger.info(f"✓ Inserted {len(video_dicts)} YouTube videos into the database")
        except Exception as e:
            logger.error(f"✗ Failed to insert YouTube videos into DB: {e}", exc_info=True)

    # -----------------------------
    # Scrape OpenAI articles
    # -----------------------------
    try:
        openai_articles: List[OpenAIArticle] = openai_scraper.get_articles(hours=hours) or []
        if openai_articles:
            article_dicts = [
                {
                    "guid": getattr(a, "guid", ""),
                    "title": getattr(a, "title", ""),
                    "url": getattr(a, "url", ""),
                    "published_at": getattr(a, "published_at", None),
                    "description": getattr(a, "description", ""),
                    "category": getattr(a, "category", ""),
                }
                for a in openai_articles
            ]
            try:
                repo.bulk_create_openai_articles(article_dicts)
                logger.info(f"✓ Inserted {len(article_dicts)} OpenAI articles into the database")
            except Exception as e:
                logger.error(f"✗ Failed to insert OpenAI articles into DB: {e}", exc_info=True)
        else:
            logger.info("No OpenAI articles found.")
    except Exception as e:
        logger.error(f"✗ Failed to fetch OpenAI articles: {e}", exc_info=True)
        openai_articles = []

    # -----------------------------
    # Scrape Anthropic articles
    # -----------------------------
    try:
        anthropic_articles: List[AnthropicArticle] = anthropic_scraper.get_articles(hours=hours) or []
        if anthropic_articles:
            article_dicts = [
                {
                    "guid": getattr(a, "guid", ""),
                    "title": getattr(a, "title", ""),
                    "url": getattr(a, "url", ""),
                    "published_at": getattr(a, "published_at", None),
                    "description": getattr(a, "description", ""),
                    "category": getattr(a, "category", ""),
                }
                for a in anthropic_articles
            ]
            try:
                repo.bulk_create_anthropic_articles(article_dicts)
                logger.info(f"✓ Inserted {len(article_dicts)} Anthropic articles into the database")
            except Exception as e:
                logger.error(f"✗ Failed to insert Anthropic articles into DB: {e}", exc_info=True)
        else:
            logger.info("No Anthropic articles found.")
    except Exception as e:
        logger.error(f"✗ Failed to fetch Anthropic articles: {e}", exc_info=True)
        anthropic_articles = []

    # -----------------------------
    # Return results
    # -----------------------------
    logger.info(f"Scraping completed: {len(youtube_videos)} YouTube videos, "
                f"{len(openai_articles)} OpenAI articles, "
                f"{len(anthropic_articles)} Anthropic articles")

    return {
        "youtube": youtube_videos,
        "openai": openai_articles,
        "anthropic": anthropic_articles,
    }


# -----------------------------
# Test runner
# -----------------------------
if __name__ == "__main__":
    results = run_scrapers(hours=168)
    print(f"YouTube videos: {len(results['youtube'])}")
    print(f"OpenAI articles: {len(results['openai'])}")
    print(f"Anthropic articles: {len(results['anthropic'])}")
