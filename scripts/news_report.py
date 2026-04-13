"""Generate an HTML summary report of current news headlines.

Usage:
    python scripts/news_report.py                # generates data/news_report.html
    python scripts/news_report.py --format text  # prints plain text to stdout
"""

import sys
import argparse
from pathlib import Path
from datetime import datetime
from collections import defaultdict

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from src.db.connection import db_connection
from src.config import DATA_DIR


def _categorise(headline, section, source):
    """Assign a theme category based on headline keywords and section."""
    hl = headline.lower()
    sec = (section or "").lower()

    if any(w in hl for w in ["iran", "hormuz", "blockade", "war", "military",
                              "sudan", "ceasefire", "naval"]):
        return "Geopolitics & Conflict"
    if any(w in hl for w in ["orban", "orbán", "hungary", "magyar", "election",
                              "starmer", "labour", "reform", "swinney",
                              "independence", "referendum", "trump", "pope",
                              "vance", "swalwell", "governor"]):
        return "Politics"
    if any(w in hl for w in ["oil", "crude", "brent", "commodity", "energy",
                              "fuel", "solar panel", "energy bill"]):
        return "Energy & Commodities"
    if any(w in hl for w in ["market", "investor", "stock", "bond", "trading",
                              "wall street", "isa", "mortgage", "credit",
                              "aston martin", "listing", "equit", "fund",
                              "private credit", "short seller", "currency",
                              "rupee", "cpi", "inflation", "pce", "gilt"]):
        return "Markets & Finance"
    if any(w in hl for w in ["ai ", "anthropic", "openai", "meta ", "google",
                              "palantir", "cyber", "algorithm", "zuckerberg",
                              "altman", "turboquant"]):
        return "Technology & AI"
    if any(w in hl for w in ["nhs", "cancer", "health", "weight-loss",
                              "novo nordisk", "gsk", "doctor", "stroke",
                              "cold sore", "brain damage"]):
        return "Health & Pharma"
    if any(w in hl for w in ["water", "cable", "school", "police", "shoplifting",
                              "housing", "living standard", "student loan",
                              "pub", "licence", "deep-fried"]):
        return "UK Domestic"
    if any(w in hl for w in ["golf", "masters", "mcilroy", "arsenal", "city",
                              "football", "sport", "sinner", "alcaraz",
                              "joshua", "fury", "romero", "tottenham",
                              "coachella", "bieber", "olivier", "paddington",
                              "sotheby", "lego", "book", "handbag"]):
        return "Sport & Culture"
    if any(w in hl for w in ["pret", "jab", "lidl", "mytheresa", "luxury",
                              "lawyer", "carmaker", "ev ", "singapore",
                              "africa", "derivative", "uzbekistan"]):
        return "Business & Corporate"

    return "Other"


def load_articles():
    """Load all articles from the database, grouped by source."""
    with db_connection() as conn:
        rows = conn.execute(
            "SELECT source, headline, summary, section, scraped_at, url "
            "FROM news_article ORDER BY source, scraped_at DESC"
        ).fetchall()
    return rows


def build_text_report(articles):
    """Build a plain-text summary report."""
    by_theme = defaultdict(list)
    for row in articles:
        theme = _categorise(row["headline"], row["section"], row["source"])
        by_theme[theme].append(row)

    # Order themes by importance
    theme_order = [
        "Geopolitics & Conflict", "Politics", "Energy & Commodities",
        "Markets & Finance", "Technology & AI", "Health & Pharma",
        "Business & Corporate", "UK Domestic", "Sport & Culture", "Other",
    ]

    lines = []
    lines.append("=" * 70)
    lines.append("NEWS SUMMARY REPORT")
    lines.append(f"Generated: {datetime.now().strftime('%Y-%m-%d %H:%M')}")

    ft_count = sum(1 for r in articles if r["source"] == "ft")
    bbc_count = sum(1 for r in articles if r["source"] == "bbc")
    lines.append(f"Sources: FT.com ({ft_count} articles) | BBC ({bbc_count} articles)")
    lines.append("=" * 70)

    for theme in theme_order:
        if theme not in by_theme:
            continue
        items = by_theme[theme]
        lines.append("")
        lines.append(f"--- {theme.upper()} ({len(items)}) ---")
        for row in items:
            src = "FT" if row["source"] == "ft" else "BBC"
            lines.append(f"  [{src}] {row['headline']}")
            if row["summary"] and row["summary"] != row["headline"]:
                lines.append(f"         {row['summary'][:100]}")

    return "\n".join(lines)


def build_html_report(articles):
    """Build an HTML summary report."""
    by_theme = defaultdict(list)
    for row in articles:
        theme = _categorise(row["headline"], row["section"], row["source"])
        by_theme[theme].append(row)

    theme_order = [
        "Geopolitics & Conflict", "Politics", "Energy & Commodities",
        "Markets & Finance", "Technology & AI", "Health & Pharma",
        "Business & Corporate", "UK Domestic", "Sport & Culture", "Other",
    ]

    theme_icons = {
        "Geopolitics & Conflict": "#c0392b",
        "Politics": "#2c3e50",
        "Energy & Commodities": "#e67e22",
        "Markets & Finance": "#27ae60",
        "Technology & AI": "#8e44ad",
        "Health & Pharma": "#16a085",
        "Business & Corporate": "#2980b9",
        "UK Domestic": "#7f8c8d",
        "Sport & Culture": "#d35400",
        "Other": "#95a5a6",
    }

    ft_count = sum(1 for r in articles if r["source"] == "ft")
    bbc_count = sum(1 for r in articles if r["source"] == "bbc")

    sections_html = []
    for theme in theme_order:
        if theme not in by_theme:
            continue
        items = by_theme[theme]
        color = theme_icons.get(theme, "#555")

        items_html = []
        for row in items:
            src = "FT" if row["source"] == "ft" else "BBC"
            src_color = "#f2c7c4" if src == "FT" else "#c4daf2"
            summary = ""
            if row["summary"] and row["summary"] != row["headline"]:
                summary = f'<p class="summary">{row["summary"][:120]}</p>'
            items_html.append(f"""
                <div class="article">
                    <span class="source" style="background:{src_color}">{src}</span>
                    <a href="{row['url']}" target="_blank">{row['headline']}</a>
                    {summary}
                </div>""")

        sections_html.append(f"""
        <div class="section">
            <h2 style="border-left: 4px solid {color}; padding-left: 12px;">
                {theme} <span class="count">({len(items)})</span>
            </h2>
            {''.join(items_html)}
        </div>""")

    return f"""<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="UTF-8">
<meta name="viewport" content="width=device-width, initial-scale=1.0">
<title>News Summary Report - {datetime.now().strftime('%Y-%m-%d')}</title>
<style>
    * {{ margin: 0; padding: 0; box-sizing: border-box; }}
    body {{ font-family: 'Georgia', serif; background: #f5f5f0; color: #333;
           max-width: 900px; margin: 0 auto; padding: 20px; }}
    header {{ background: #1a1a2e; color: #fff; padding: 30px; margin: -20px -20px 30px;
             text-align: center; }}
    header h1 {{ font-size: 28px; margin-bottom: 8px; letter-spacing: 1px; }}
    header .meta {{ font-size: 14px; color: #aaa; }}
    header .stats {{ margin-top: 12px; font-size: 13px; }}
    header .stats span {{ background: rgba(255,255,255,0.15); padding: 4px 12px;
                          border-radius: 3px; margin: 0 4px; }}
    .section {{ margin-bottom: 30px; }}
    h2 {{ font-size: 18px; color: #1a1a2e; margin-bottom: 12px; }}
    h2 .count {{ font-weight: normal; color: #888; font-size: 14px; }}
    .article {{ padding: 10px 0; border-bottom: 1px solid #e0e0d8; }}
    .article:last-child {{ border-bottom: none; }}
    .article a {{ color: #1a1a2e; text-decoration: none; font-size: 15px;
                  line-height: 1.4; }}
    .article a:hover {{ color: #c0392b; }}
    .source {{ display: inline-block; font-size: 10px; font-weight: bold;
               padding: 2px 6px; border-radius: 3px; margin-right: 6px;
               vertical-align: middle; font-family: sans-serif; }}
    .summary {{ font-size: 13px; color: #666; margin-top: 4px; padding-left: 42px; }}
</style>
</head>
<body>
<header>
    <h1>NEWS SUMMARY</h1>
    <div class="meta">{datetime.now().strftime('%A %d %B %Y, %H:%M')}</div>
    <div class="stats">
        <span>FT.com: {ft_count} articles</span>
        <span>BBC: {bbc_count} articles</span>
        <span>Total: {ft_count + bbc_count}</span>
    </div>
</header>
{''.join(sections_html)}
</body>
</html>"""


def main():
    parser = argparse.ArgumentParser(description="News summary report")
    parser.add_argument("--format", choices=["html", "text"], default="html")
    args = parser.parse_args()

    articles = load_articles()

    if args.format == "text":
        print(build_text_report(articles))
    else:
        report = build_html_report(articles)
        out = DATA_DIR / "news_report.html"
        out.write_text(report, encoding="utf-8")
        print(f"Report saved to {out}")


if __name__ == "__main__":
    main()
