import psycopg2

# DB credentials
conn = psycopg2.connect(
    host="localhost",
    port=5432,
    user="YOUR_DB_USER",
    password="YOUR_DB_PASSWORD",
    dbname="YOUR_DB_NAME"
)

cur = conn.cursor()

# Tables
cur.execute("SELECT table_name FROM information_schema.tables WHERE table_schema='public';")
tables = cur.fetchall()
print("Tables in DB:", tables)

# Row count
cur.execute("SELECT COUNT(*) FROM public.openai_articles;")
count = cur.fetchone()[0]
print("Total rows in openai_articles:", count)

# Top 5 rows
cur.execute("SELECT title, category, published_at FROM public.openai_articles ORDER BY published_at DESC LIMIT 5;")
rows = cur.fetchall()
for row in rows:
    print(row)

cur.close()
conn.close()
