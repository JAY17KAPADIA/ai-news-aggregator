import os
import json
from typing import List
from pathlib import Path
from pydantic import BaseModel, Field
from dotenv import load_dotenv
from openai import OpenAI

# -----------------------------
# Load .env
# -----------------------------
# Absolute path to your .env file
env_path = Path(r"D:\ai-news-aggregator-master\ai-news-aggregator-master\.env")
load_dotenv(env_path)

OPENROUTER_API_KEY = os.getenv("OPENROUTER_API_KEY")
OPENROUTER_BASE_URL = os.getenv("OPENROUTER_BASE_URL", "https://openrouter.ai/api/v1")

if not OPENROUTER_API_KEY:
    raise ValueError("❌ OPENROUTER_API_KEY not found in .env")

# -----------------------------
# Pydantic models
# -----------------------------
class RankedArticle(BaseModel):
    digest_id: str
    relevance_score: float
    rank: int
    reasoning: str

class RankedDigestList(BaseModel):
    articles: List[RankedArticle]

# -----------------------------
# Curator prompt
# -----------------------------
CURATOR_PROMPT = """You are an expert AI news curator specializing in personalized content ranking for AI professionals.

Rank articles and return JSON:
- digest_id
- relevance_score (0.0-10.0)
- rank (1 = most relevant)
- reasoning
"""

# -----------------------------
# Curator Agent
# -----------------------------
class CuratorAgent:
    def __init__(self, user_profile: dict):
        self.client = OpenAI(
            api_key=OPENROUTER_API_KEY,
            base_url=OPENROUTER_BASE_URL
        )
        self.model = "mistralai/devstral-2512:free"
        self.user_profile = user_profile
        self.system_prompt = self._build_system_prompt()

    def _build_system_prompt(self) -> str:
        interests = "\n".join(f"- {i}" for i in self.user_profile.get("interests", []))
        preferences = self.user_profile.get("preferences", {})
        pref_text = "\n".join(f"- {k}: {v}" for k, v in preferences.items())
        return f"{CURATOR_PROMPT}\nUser Profile:\nName: {self.user_profile['name']}\nBackground: {self.user_profile['background']}\nExpertise: {self.user_profile['expertise_level']}\nInterests:\n{interests}\nPreferences:\n{pref_text}"

    def rank_digests(self, digests: List[dict]) -> List[RankedArticle]:
        if not digests:
            return []

        digest_text = "\n\n".join(
            f"ID: {d['id']}\nTitle: {d['title']}\nSummary: {d['summary']}\nType: {d['article_type']}"
            for d in digests
        )

        user_prompt = f"Rank these {len(digests)} AI news digests based on the user profile.\n\n{digest_text}"

        try:
            response = self.client.chat.completions.create(
                model=self.model,
                messages=[
                    {"role": "system", "content": self.system_prompt},
                    {"role": "user", "content": user_prompt}
                ],
                temperature=0.3,
                response_format={"type": "json_object"}
            )

            # Safe parsing
            response_text = response.choices[0].message.content
            data = json.loads(response_text) if response_text else {}
            ranked_articles = [RankedArticle(**a) for a in data.get("articles", [])]
            return ranked_articles

        except Exception as e:
            print("❌ Error ranking digests:", e)
            return []

# -----------------------------
# Runnable script
# -----------------------------
if __name__ == "__main__":
    user_profile = {
        "name": "Jay Kapadia",
        "background": "AI and software development",
        "expertise_level": "Intermediate",
        "interests": ["AI models", "Machine Learning research", "Open Source AI tools"],
        "preferences": {"format": "concise", "focus": "technical depth"}
    }

    sample_digests = [
        {"id": "openai-2026-01", "article_type": "AI Model",
         "title": "OpenAI releases GPT-4o Mini",
         "summary": "OpenAI ne GPT-4o Mini release kiya, lightweight reasoning model"},
        {"id": "google-gemini-2026", "article_type": "Tech News",
         "title": "Google announces Gemini updates",
         "summary": "Google ne Gemini tools update kiye developers ke liye"}
    ]

    curator = CuratorAgent(user_profile)

    print("\n--- RANKING DIGESTS ---\n")
    ranked_articles = curator.rank_digests(sample_digests)

    if ranked_articles:
        for a in ranked_articles:
            print(f"Rank {a.rank}: {a.title} (Score: {a.relevance_score})")
            print(f"Reasoning: {a.reasoning}\n")
    else:
        print("❌ No articles ranked")
