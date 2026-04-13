"""Scrape news headlines from FT.com and BBC.

Usage:
    python scripts/load_news.py               # all sources
    python scripts/load_news.py --source ft   # FT only
    python scripts/load_news.py --source bbc  # BBC only

FT.com authentication options:
    1. Launch Chrome with: chrome.exe --remote-debugging-port=9222 --remote-allow-origins=*
       Then run: python scripts/load_news.py --source ft
    2. Save FT.com homepage as HTML (Ctrl+S in Chrome) and use:
       python scripts/load_news.py --source ft --html-file path/to/ft.html
"""

import sys
import argparse
import logging
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from src.db.connection import db_connection
from src.db.schema import create_schema
from src.pipeline.news import load_ft_news, load_bbc_news, load_all_news

logging.basicConfig(level=logging.INFO, format="%(levelname)s: %(message)s")


def main():
    parser = argparse.ArgumentParser(description="Scrape news headlines")
    parser.add_argument(
        "--source",
        choices=["ft", "bbc"],
        help="Single source to scrape (default: all)",
    )
    parser.add_argument(
        "--html-file",
        help="Path to a saved FT.com HTML file (bypass cookie extraction)",
    )
    args = parser.parse_args()

    with db_connection() as conn:
        create_schema(conn)

        if args.source == "ft":
            n = load_ft_news(conn, html_file=args.html_file)
            print(f"Loaded {n} new FT articles")
        elif args.source == "bbc":
            n = load_bbc_news(conn)
            print(f"Loaded {n} new BBC articles")
        else:
            n = load_all_news(conn, html_file=args.html_file)
            print(f"Loaded {n} new articles total")


if __name__ == "__main__":
    main()
