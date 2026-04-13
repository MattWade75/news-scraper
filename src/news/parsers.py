"""HTML parsers for FT.com and BBC News homepages.

Pure functions: HTML string in, list of article dicts out.
"""

import logging
from bs4 import BeautifulSoup

log = logging.getLogger(__name__)

BASE_FT = "https://www.ft.com"
BASE_BBC = "https://www.bbc.co.uk"


def parse_ft_homepage(html):
    """Extract headlines and summaries from FT.com homepage HTML.

    Returns list of dicts: {url, headline, summary, section}.
    """
    soup = BeautifulSoup(html, "html.parser")
    articles = []
    seen_urls = set()

    # FT uses <a> tags with data-trackable="heading-link" inside story containers
    for link in soup.find_all("a", attrs={"data-trackable": "heading-link"}):
        try:
            headline = link.get_text(strip=True)
            if not headline:
                continue

            href = link.get("href", "")
            if not href or not href.startswith("/content/"):
                continue

            url = BASE_FT + href
            if url in seen_urls:
                continue
            seen_urls.add(url)

            # Look for standfirst/summary near the link
            summary = None
            parent = link.find_parent(["div", "li", "article"])
            if parent:
                standfirst = parent.find(
                    class_=lambda c: c and "standfirst" in c
                )
                if standfirst:
                    summary = standfirst.get_text(strip=True)

            # Try to get section/topic
            section = None
            if parent:
                topic = parent.find(
                    class_=lambda c: c and ("topic" in c or "tag" in c)
                )
                if topic:
                    section = topic.get_text(strip=True)

            articles.append({
                "url": url,
                "headline": headline,
                "summary": summary,
                "section": section,
            })
        except Exception as e:
            log.debug("Skipping FT article parse error: %s", e)
            continue

    if not articles:
        # Fallback: try broader heading selectors
        for heading in soup.find_all(["h2", "h3"]):
            link = heading.find("a")
            if not link:
                continue
            try:
                headline = link.get_text(strip=True)
                href = link.get("href", "")
                if not headline or not href.startswith("/"):
                    continue
                url = BASE_FT + href
                if url in seen_urls:
                    continue
                seen_urls.add(url)
                articles.append({
                    "url": url,
                    "headline": headline,
                    "summary": None,
                    "section": None,
                })
            except Exception:
                continue

    if not articles:
        log.warning("FT parser found 0 articles — page structure may have changed")

    return articles


def parse_bbc_homepage(html):
    """Extract headlines and summaries from BBC News homepage HTML.

    Returns list of dicts: {url, headline, summary, section}.
    """
    soup = BeautifulSoup(html, "html.parser")
    articles = []
    seen_urls = set()

    # BBC News uses heading elements (h2, h3) containing links
    for heading in soup.find_all(["h2", "h3"]):
        link = heading.find("a")
        if not link:
            continue
        try:
            headline = link.get_text(strip=True)
            href = link.get("href", "")
            if not headline:
                continue

            # Normalize URL
            if href.startswith("/"):
                url = BASE_BBC + href
            elif href.startswith("http"):
                url = href
            else:
                continue

            # Filter to news articles only
            if "/news/" not in url and "/sport/" not in url:
                continue

            if url in seen_urls:
                continue
            seen_urls.add(url)

            # Look for summary in parent card/promo container
            summary = None
            parent = link.find_parent(["div", "li", "article"])
            if parent:
                for p in parent.find_all("p"):
                    text = p.get_text(strip=True)
                    if text and len(text) > 20:
                        summary = text
                        break

            # Try to extract section from URL path
            section = None
            if "/news/" in url:
                parts = url.split("/news/")
                if len(parts) > 1:
                    topic = parts[1].split("/")[0].split("-")[0]
                    if topic and not topic.isdigit():
                        section = topic.title()

            articles.append({
                "url": url,
                "headline": headline,
                "summary": summary,
                "section": section,
            })
        except Exception as e:
            log.debug("Skipping BBC article parse error: %s", e)
            continue

    if not articles:
        log.warning("BBC parser found 0 articles — page structure may have changed")

    return articles
