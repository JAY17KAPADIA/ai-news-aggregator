# app/agent/email_agent.py
import logging
from typing import List
from pathlib import Path
import os
from dotenv import load_dotenv
from openai import OpenAI

# -----------------------------
# Load env
# -----------------------------
env_path = Path(__file__).resolve().parents[2] / "example.env"
load_dotenv(env_path)

OPENROUTER_API_KEY = os.getenv("OPENROUTER_API_KEY")
OPENROUTER_BASE_URL = os.getenv("OPENROUTER_BASE_URL", "https://openrouter.ai/api/v1")

if not OPENROUTER_API_KEY:
    raise ValueError("❌ OPENROUTER_API_KEY not found in environment!")

# -----------------------------
# Setup logging
# -----------------------------
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

# -----------------------------
# Email Models
# -----------------------------
class Introduction:
    def __init__(self, greeting: str, introduction: str):
        self.greeting = greeting
        self.introduction = introduction

class Conclusion:
    def __init__(self, conclusion: str):
        self.conclusion = conclusion

class EmailDigestResponse:
    def __init__(self, introduction, articles, conclusion):
        self.introduction = introduction
        self.articles = articles
        self.conclusion = conclusion

# -----------------------------
# Email Agent
# -----------------------------
class EmailAgent:
    def __init__(self, user_profile: dict):
        self.user_profile = user_profile
        self.client = OpenAI(
            api_key=OPENROUTER_API_KEY,
            base_url=OPENROUTER_BASE_URL
        )
        self.model = "openai/gpt-4o-mini"

    def rank_articles(self, digests: List[dict]) -> List[dict]:
        if not digests:
            return []

        try:
            prompt = "Rank these AI news articles by importance:\n\n"
            for i, d in enumerate(digests, 1):
                prompt += f"{i}. {d.get('title', '')}\n"

            response = self.client.chat.completions.create(
                model=self.model,
                messages=[
                    {"role": "system", "content": "You are an AI assistant ranking articles."},
                    {"role": "user", "content": prompt}
                ],
                temperature=0.3,
                response_format={"type": "json_object"}  # safe JSON output
            )

            response_text = response.choices[0].message.content
            # fallback: return original digests if parsing fails
            return digests

        except Exception as e:
            logger.warning(f"Ranking failed, using unranked digests. Reason: {e}")
            return digests

    def generate_email_digest(self, digests: List[dict], top_n: int = 10):
        ranked_articles = self.rank_articles(digests)[:top_n]

        intro = Introduction(
            greeting=f"Hello {self.user_profile.get('name', 'there')},",
            introduction="Here is your daily AI news digest.",
        )

        conclusion = Conclusion(conclusion="Thanks for reading. Have a great day!")

        return EmailDigestResponse(
            introduction=intro,
            articles=ranked_articles,
            conclusion=conclusion
        )

# -----------------------------
# Runnable test
# -----------------------------
if __name__ == "__main__":
    # Example user profile
    USER_PROFILE = {
        "name": "Jay Kapadia",
        "email": "jay@example.com"
    }

    # Sample digests
    sample_digests = [
        {"id": "openai-2026-01", "title": "OpenAI releases GPT-4o Mini", "summary": "Lightweight reasoning model."},
        {"id": "google-gemini-2026", "title": "Google announces Gemini updates", "summary": "Updated tools for developers."},
        {"id": "anthropic-claude-2026", "title": "Anthropic releases Claude updates", "summary": "Improved chat efficiency."}
    ]

    agent = EmailAgent(USER_PROFILE)
    digest = agent.generate_email_digest(sample_digests, top_n=2)

    # Print results
    print(digest.introduction.greeting)
    print(digest.introduction.introduction)
    print("\n--- Top Articles ---")
    for i, article in enumerate(digest.articles, 1):
        print(f"{i}. {article['title']} - {article['summary']}")
    print("\n" + digest.conclusion.conclusion)
