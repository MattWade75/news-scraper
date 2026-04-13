"""HTTP transport for fetching news homepages."""

import requests

from src.config import NEWS_URLS, NEWS_USER_AGENT
from src.news.cookies import fetch_ft_via_cdp


def fetch_ft_homepage():
    """Fetch FT.com homepage HTML via Chrome CDP.

    Launches a temporary Chrome instance to bypass Cloudflare and
    app-bound cookie encryption. Returns rendered HTML.
    """
    return fetch_ft_via_cdp()


def fetch_bbc_homepage():
    """Fetch BBC News homepage HTML (no auth needed).

    Returns:
        HTML string.
    """
    resp = requests.get(
        NEWS_URLS["bbc"],
        timeout=30,
        headers={"User-Agent": NEWS_USER_AGENT},
    )
    resp.raise_for_status()
    return resp.text
