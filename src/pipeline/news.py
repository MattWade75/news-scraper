"""Scrape news homepages and store headlines in the database."""

import logging

from src.news.scrapers import fetch_ft_homepage, fetch_bbc_homepage
from src.news.parsers import parse_ft_homepage, parse_bbc_homepage
from src.db.queries import insert_news_articles

log = logging.getLogger(__name__)


def load_ft_news(conn, html_file=None):
    """Scrape FT.com homepage and store new articles.

    Args:
        conn: Database connection.
        html_file: Optional path to a saved FT.com HTML file.
                   If provided, reads from file instead of using Chrome CDP.
    """
    if html_file:
        log.info("Reading FT homepage from file: %s", html_file)
        with open(html_file, "r", encoding="utf-8") as f:
            html = f.read()
    else:
        html = fetch_ft_homepage()

    articles = parse_ft_homepage(html)
    n = insert_news_articles(conn, "ft", articles)
    conn.commit()
    log.info("FT: %d new articles (of %d scraped)", n, len(articles))
    return n


def load_bbc_news(conn):
    """Scrape BBC News homepage and store new articles."""
    html = fetch_bbc_homepage()
    articles = parse_bbc_homepage(html)
    n = insert_news_articles(conn, "bbc", articles)
    conn.commit()
    log.info("BBC: %d new articles (of %d scraped)", n, len(articles))
    return n


def load_all_news(conn, html_file=None):
    """Scrape all configured news sources."""
    total = 0
    for name, loader in [("ft", load_ft_news), ("bbc", load_bbc_news)]:
        try:
            if name == "ft":
                total += loader(conn, html_file=html_file)
            else:
                total += loader(conn)
        except Exception as e:
            log.error("News load failed for %s: %s", name, e)
    return total
