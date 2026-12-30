import ipaddress
import socket
from urllib.parse import quote_plus, urljoin, urlparse

import feedparser
import httpx
from playwright.sync_api import sync_playwright

from app.config import get_settings


def normalize_url(raw: str) -> str:
    url = (raw or "").strip()
    if not url:
        return ""
    if "://" not in url:
        url = "https://" + url
    parsed = urlparse(url)
    host = (parsed.hostname or "").lower()
    if parsed.scheme not in ("http", "https") or "." not in host or " " in parsed.netloc:
        return ""
    return f"{parsed.scheme}://{parsed.netloc.lower()}{parsed.path.rstrip('/')}"


def is_public_host(url: str) -> bool:
    """The Sheet is editable by others, so refuse internal addresses."""
    infos = socket.getaddrinfo(urlparse(url).hostname, None)
    return all(ipaddress.ip_address(i[4][0]).is_global for i in infos)


def _read(page, url: str, timeout: int) -> dict:
    response = page.goto(url, wait_until="domcontentloaded", timeout=timeout)
    if response and response.status >= 400:
        raise RuntimeError(f"HTTP {response.status}")
    page.wait_for_timeout(1500)  # let client-side rendering finish
    meta = page.locator('meta[name="description"]')
    description = meta.first.get_attribute("content", timeout=2000) if meta.count() else ""
    return {"url": page.url, "title": page.title(), "description": description or "",
            "text": " ".join(page.inner_text("body", timeout=timeout).split())[:5000]}


def scrape_site(website: str) -> dict:
    url = normalize_url(website)
    if not url:
        return {"ok": False, "error": "Missing or invalid website", "pages": []}
    timeout = get_settings().scrape_timeout_ms
    pages, error = [], ""
    try:
        if not is_public_host(url):
            raise ValueError("Non-public address refused")
        with sync_playwright() as p:
            browser = p.chromium.launch(args=["--disable-dev-shm-usage"])
            try:
                page = browser.new_page()
                for target in (url, urljoin(url + "/", "/about")):
                    try:
                        pages.append(_read(page, target, timeout))
                    except Exception as exc:    # noqa: BLE001
                        error = error or str(exc)[:300]
            finally:
                browser.close()
    except Exception as exc:    # noqa: BLE001
        error = str(exc)[:300]
    return {"ok": any(len(x["text"]) >= 200 for x in pages), "error": error, "pages": pages}


def fetch_news(name: str) -> dict:
    feed_url = ("https://news.google.com/rss/search?q="
                f"{quote_plus(name)}&hl=en-US&gl=US&ceid=US:en")
    try:
        response = httpx.get(feed_url, timeout=15, follow_redirects=True)
        response.raise_for_status()
        entries = feedparser.parse(response.content).entries[:8]
        items = [{"title": e.get("title", ""), "published": e.get("published", "")}
                 for e in entries]
        return {"ok": bool(items), "error": "", "items": items}
    except Exception as exc:    # noqa: BLE001
        return {"ok": False, "error": str(exc)[:300], "items": []}


def enrich(name: str, website: str) -> dict:
    return {"website": scrape_site(website), "news": fetch_news(name)}
