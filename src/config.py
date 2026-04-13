"""Central configuration — paths, constants, defaults."""

from pathlib import Path

# ── Paths ──────────────────────────────────────────────────────────────
PROJECT_ROOT = Path(__file__).resolve().parent.parent
DATA_DIR = PROJECT_ROOT / "data"
DB_PATH = DATA_DIR / "news.db"

# ── News scraping ────────────────────────────────────────────────────
NEWS_URLS = {
    "ft": "https://www.ft.com/",
    "bbc": "https://www.bbc.co.uk/news",
}
NEWS_USER_AGENT = (
    "Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
    "AppleWebKit/537.36 (KHTML, like Gecko) "
    "Chrome/124.0.0.0 Safari/537.36"
)
