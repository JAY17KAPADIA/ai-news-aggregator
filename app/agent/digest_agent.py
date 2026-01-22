# app/agent/digest_agent.py
from datetime import datetime
import psycopg2

# -----------------------------
# PostgreSQL config
# -----------------------------
DB_CONFIG = {
    "host": "localhost",
    "database": "ai_news_aggregator",
    "user": "postgres",
    "password": "postgres",
    "port": 5432
}



# -----------------------------
# Initialize table if not exists
# -----------------------------
def init_table():
    conn = None
    cur = None
    try:
        conn = psycopg2.connect(**DB_CONFIG)
        cur = conn.cursor()
        cur.execute("""
            CREATE TABLE IF NOT EXISTS digests (
                id SERIAL PRIMARY KEY,
                digest_id TEXT UNIQUE,
                article_type TEXT,
                title TEXT,
                summary TEXT,
                url TEXT,
                relevance_score FLOAT,
                created_at TIMESTAMP
            )
        """)
        conn.commit()
        print("✓ Table 'digests' ready!")
    except Exception as e:
        print("❌ Error initializing table:", e)
    finally:
        if cur:
            cur.close()
        if conn:
            conn.close()

# -----------------------------
# Save to DB
# -----------------------------
def save_to_db(digests):
    init_table()  # ensure table exists
    conn = None
    cur = None
    try:
        conn = psycopg2.connect(**DB_CONFIG)
        cur = conn.cursor()
        for d in digests:
            cur.execute("""
                INSERT INTO digests (digest_id, article_type, title, summary, url, relevance_score, created_at)
                VALUES (%s, %s, %s, %s, %s, %s, %s)
                ON CONFLICT (digest_id) DO NOTHING
            """, (
                d["digest_id"],
                d["article_type"],
                d["title"],
                d["summary"],
                d["url"],
                d.get("relevance_score", 0.0),
                d.get("created_at", datetime.now())
            ))
        conn.commit()
        print(f"✓ {len(digests)} articles inserted successfully!")
    except Exception as e:
        print("❌ Error saving to database:", e)
    finally:
        if cur:
            cur.close()
        if conn:
            conn.close()

# -----------------------------
# Fetch digests for pipeline
# -----------------------------
def fetch_digest_articles():
    init_table()  # ensure table exists
    conn = None
    cur = None
    try:
        conn = psycopg2.connect(**DB_CONFIG)
        cur = conn.cursor()
        cur.execute("""
            SELECT digest_id, article_type, title, summary, url, relevance_score, created_at
            FROM digests
            ORDER BY created_at DESC
        """)
        articles = cur.fetchall()

        # Add rank dynamically for Pydantic
        result = []
        for idx, a in enumerate(articles, start=1):
            result.append({
                "digest_id": a[0],
                "article_type": a[1],
                "title": a[2],
                "summary": a[3],
                "url": a[4],
                "relevance_score": a[5] if a[5] is not None else 0.0,
                "created_at": a[6],
                "rank": idx
            })
        return result
    except Exception as e:
        print("❌ Error fetching articles:", e)
        return []
    finally:
        if cur:
            cur.close()
        if conn:
            conn.close()

# -----------------------------
# Compatibility function for main.py
# -----------------------------
def get_digests():
    """Return digest list for compatibility"""
    return fetch_digest_articles()

# -----------------------------
# DigestAgent class for pipeline usage
# -----------------------------
class DigestAgent:
    """Wrapper class for pipeline compatibility"""

    def __init__(self):
        # Nothing needed here for now
        pass

    def get_digests(self):
        """Return all digests"""
        return fetch_digest_articles()

    def save_digests(self, digests):
        """Save a list of digests"""
        save_to_db(digests)

# -----------------------------
# Main for testing
# -----------------------------
if __name__ == "__main__":
    print("\n--- DAILY DIGEST ---\n")
    for i, d in enumerate( start=1):
        print(f"{i}. {d['title']}")
    save_to_db()
    print("\n--- FETCHED FROM DB ---\n")
    fetched = fetch_digest_articles()
    for i, d in enumerate(fetched, start=1):
        print(f"{i}. {d['title']} (Rank: {d['rank']}, Score: {d['relevance_score']})")
