"""Parameterized read/write helpers for news articles."""

import hashlib


def _url_hash(url):
    return hashlib.sha256(url.encode()).hexdigest()


def insert_news_articles(conn, source, articles):
    """Bulk insert news articles with dedup via INSERT OR IGNORE.

    articles: list of dicts with keys url, headline, summary, section,
              published_at (all optional except url and headline).
    Returns number of new rows inserted.
    """
    rows = [
        (source, _url_hash(a["url"]), a["url"], a["headline"],
         a.get("summary"), a.get("section"), a.get("published_at"))
        for a in articles
    ]
    cursor = conn.executemany("""
        INSERT OR IGNORE INTO news_article
            (source, url_hash, url, headline, summary, section, published_at)
        VALUES (?, ?, ?, ?, ?, ?, ?)
    """, rows)
    return cursor.rowcount


def get_news_articles(conn, source=None, since=None, limit=100):
    """Retrieve news articles, optionally filtered by source and date."""
    sql = "SELECT * FROM news_article WHERE 1=1"
    params = []
    if source:
        sql += " AND source = ?"
        params.append(source)
    if since:
        sql += " AND scraped_at >= ?"
        params.append(since)
    sql += " ORDER BY scraped_at DESC LIMIT ?"
    params.append(limit)
    return conn.execute(sql, params).fetchall()
