"""Fetch FT.com homepage via Chrome DevTools Protocol.

Chrome 127+ uses app-bound encryption (v20) which prevents external tools
from reading cookies directly. Instead, this module launches a temporary
Chrome instance with the user's profile data and uses CDP to extract the
rendered page content. This works because Chrome itself can decrypt the
cookies internally.

The approach:
1. Copy Chrome profile files to a temp directory
2. Launch Chrome with --remote-debugging-port on the temp profile
3. Navigate to FT.com and wait for the page to load
4. Extract the rendered HTML via CDP Runtime.evaluate
5. Clean up the temp Chrome instance
"""

import json
import logging
import os
import shutil
import subprocess
import time

import requests
import websocket

from src.config import NEWS_USER_AGENT

log = logging.getLogger(__name__)

_CDP_PORT = 9222
_CHROME_USER_DATA = os.path.join(
    os.environ.get("LOCALAPPDATA", ""), "Google", "Chrome", "User Data"
)
_TEMP_PROFILE = os.path.join(
    os.environ.get("TEMP", os.environ.get("TMP", ".")),
    "chrome_news_scraper",
)


def _find_chrome_exe():
    """Locate the Chrome executable on Windows."""
    for path in [
        os.path.join(os.environ.get("PROGRAMFILES", ""),
                     "Google", "Chrome", "Application", "chrome.exe"),
        os.path.join(os.environ.get("PROGRAMFILES(X86)", ""),
                     "Google", "Chrome", "Application", "chrome.exe"),
        os.path.join(os.environ.get("LOCALAPPDATA", ""),
                     "Google", "Chrome", "Application", "chrome.exe"),
    ]:
        if os.path.exists(path):
            return path
    raise RuntimeError("Chrome executable not found")


def _is_cdp_available():
    """Check if Chrome is listening on the CDP port."""
    try:
        resp = requests.get(f"http://127.0.0.1:{_CDP_PORT}/json/version",
                            timeout=2)
        return resp.status_code == 200
    except Exception:
        return False


def _prepare_temp_profile():
    """Copy essential Chrome profile files to a temp directory."""
    if os.path.exists(_TEMP_PROFILE):
        shutil.rmtree(_TEMP_PROFILE, ignore_errors=True)

    os.makedirs(os.path.join(_TEMP_PROFILE, "Default", "Network"), exist_ok=True)

    files_to_copy = [
        ("Local State", "Local State"),
        ("Default/Network/Cookies", "Default/Network/Cookies"),
        ("Default/Network/Cookies-journal", "Default/Network/Cookies-journal"),
        ("Default/Preferences", "Default/Preferences"),
        ("Default/Secure Preferences", "Default/Secure Preferences"),
    ]
    for src_rel, dst_rel in files_to_copy:
        src = os.path.join(_CHROME_USER_DATA, src_rel)
        dst = os.path.join(_TEMP_PROFILE, dst_rel)
        if os.path.exists(src):
            try:
                shutil.copy2(src, dst)
            except PermissionError:
                log.debug("Could not copy %s (file locked)", src_rel)


def _launch_chrome_cdp(url=None):
    """Launch Chrome with CDP enabled using the temp profile.

    Returns the subprocess.Popen object.
    """
    chrome_exe = _find_chrome_exe()
    cmd = [
        chrome_exe,
        f"--remote-debugging-port={_CDP_PORT}",
        "--remote-allow-origins=*",
        f"--user-data-dir={_TEMP_PROFILE}",
        "--no-first-run",
        "--disable-default-apps",
    ]
    if url:
        cmd.append(url)

    proc = subprocess.Popen(cmd, stdout=subprocess.DEVNULL,
                            stderr=subprocess.DEVNULL)

    for _ in range(30):
        if _is_cdp_available():
            return proc
        time.sleep(0.5)

    proc.kill()
    raise RuntimeError("Chrome did not start with CDP enabled")


def _cdp_get_page_html(url, wait_seconds=12):
    """Navigate to a URL via CDP and return the rendered HTML."""
    # Find or create a tab with the target URL
    tabs = requests.get(f"http://127.0.0.1:{_CDP_PORT}/json", timeout=5).json()
    target_tab = None
    for t in tabs:
        if url.rstrip("/") in t.get("url", "").rstrip("/"):
            target_tab = t
            break

    if not target_tab:
        # Navigate the first available tab
        if tabs:
            target_tab = tabs[0]
            ws = websocket.create_connection(
                target_tab["webSocketDebuggerUrl"], timeout=15
            )
            ws.send(json.dumps({
                "id": 1,
                "method": "Page.navigate",
                "params": {"url": url}
            }))
            ws.recv()
            ws.close()
            time.sleep(wait_seconds)
            # Re-fetch tabs to get updated info
            tabs = requests.get(
                f"http://127.0.0.1:{_CDP_PORT}/json", timeout=5
            ).json()
            target_tab = tabs[0]
        else:
            raise RuntimeError("No browser tabs available")

    time.sleep(wait_seconds)

    ws = websocket.create_connection(
        target_tab["webSocketDebuggerUrl"], timeout=15
    )
    try:
        ws.send(json.dumps({
            "id": 1,
            "method": "Runtime.evaluate",
            "params": {"expression": "document.documentElement.outerHTML"}
        }))
        result = json.loads(ws.recv())
        html = result.get("result", {}).get("result", {}).get("value", "")

        # If Cloudflare challenge, wait and retry
        if "Just a moment" in html[:2000]:
            log.info("Cloudflare challenge detected, waiting...")
            time.sleep(10)
            ws.send(json.dumps({
                "id": 2,
                "method": "Runtime.evaluate",
                "params": {"expression": "document.documentElement.outerHTML"}
            }))
            result = json.loads(ws.recv())
            html = result.get("result", {}).get("result", {}).get("value", "")

        return html
    finally:
        ws.close()


def _kill_temp_chrome():
    """Kill Chrome instances running from the temp profile."""
    subprocess.run(
        ["taskkill", "/F", "/IM", "chrome.exe"],
        stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL,
    )


def fetch_ft_via_cdp():
    """Fetch the FT.com homepage HTML using Chrome CDP.

    Launches a temporary Chrome instance, navigates to FT.com,
    and returns the rendered HTML. Cleans up afterward.
    """
    already_running = _is_cdp_available()
    proc = None

    if not already_running:
        log.info("Launching Chrome with CDP on port %d...", _CDP_PORT)
        _prepare_temp_profile()
        proc = _launch_chrome_cdp(url="https://www.ft.com/")

    try:
        html = _cdp_get_page_html("https://www.ft.com/")
        if not html or len(html) < 1000:
            raise RuntimeError("FT.com returned empty or minimal page")
        log.info("Fetched FT.com homepage (%d bytes)", len(html))
        return html
    finally:
        if proc:
            proc.kill()
            proc.wait()
