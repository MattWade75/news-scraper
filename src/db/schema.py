"""SQLite schema definitions for news articles."""

SCHEMA_SQL = """
PRAGMA journal_mode=WAL;
PRAGMA foreign_keys=ON;

-- ── News articles ───────────────────────────────────────────────────
CREATE TABLE IF NOT EXISTS news_article (
    source           TEXT NOT NULL,       -- 'ft' or 'bbc'
    url_hash         TEXT NOT NULL,       -- SHA-256 hex of article URL (dedup key)
    url              TEXT NOT NULL,
    headline         TEXT NOT NULL,
    summary          TEXT,
    section          TEXT,                -- e.g. 'Markets', 'World', 'UK'
    published_at     TEXT,
    scraped_at       TEXT NOT NULL DEFAULT (datetime('now')),
    PRIMARY KEY (source, url_hash)
) WITHOUT ROWID;

CREATE INDEX IF NOT EXISTS idx_news_scraped
    ON news_article(scraped_at);
CREATE INDEX IF NOT EXISTS idx_news_source_date
    ON news_article(source, scraped_at);
"""


def create_schema(conn):
    """Execute all schema DDL on the given connection."""
    conn.executescript(SCHEMA_SQL)
