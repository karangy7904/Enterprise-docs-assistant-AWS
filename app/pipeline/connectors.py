from __future__ import annotations
import hashlib, json, time
from urllib.parse import urlparse
import requests
import feedparser
from bs4 import BeautifulSoup
from app import config

SESSION = requests.Session()
SESSION.headers.update({"User-Agent": config.USER_AGENT})

def _get(url: str):
    response = SESSION.get(url, timeout=config.REQUEST_TIMEOUT)
    response.raise_for_status()
    return response

def _hash(value: str) -> str:
    return hashlib.sha256(value.encode("utf-8")).hexdigest()

def fetch_web(url: str, tags=None) -> dict:
    response = _get(url)
    content_type = response.headers.get("content-type", "").lower()
    if "pdf" in content_type or url.lower().endswith(".pdf"):
        return {"source_type": "pdf", "url": url, "body": response.content,
                "content_type": "application/pdf", "tags": tags or []}
    soup = BeautifulSoup(response.text, "html.parser")
    for node in soup(["script", "style", "nav", "footer", "header", "noscript"]):
        node.decompose()
    title = soup.title.get_text(" ", strip=True) if soup.title else url
    main = soup.find("main") or soup.find("article") or soup.body or soup
    text = main.get_text("\n", strip=True)
    return {"source_type": "web", "url": response.url, "title": title,
            "body": text, "raw": response.content, "content_type": content_type,
            "etag": response.headers.get("ETag"), "last_modified": response.headers.get("Last-Modified"),
            "tags": tags or []}

def fetch_pdf(url: str, tags=None) -> dict:
    response = _get(url)
    return {"source_type": "pdf", "url": response.url, "body": response.content,
            "content_type": "application/pdf", "tags": tags or []}

def discover_sitemap(url: str, max_urls=20) -> list[str]:
    response = _get(url)
    soup = BeautifulSoup(response.content, "xml")
    urls = [loc.get_text(strip=True) for loc in soup.find_all("loc")]
    return urls[:max_urls]

def fetch_rss(url: str, max_items=20) -> list[dict]:
    feed = feedparser.parse(url)
    items = []
    for entry in feed.entries[:max_items]:
        link = getattr(entry, "link", "")
        if link:
            items.append(fetch_web(link, tags=["rss"]))
            time.sleep(0.2)
    return items

def fetch_api(url: str, text_fields=None, id_field=None, tags=None) -> dict:
    response = _get(url)
    payload = response.json()
    records = payload if isinstance(payload, list) else payload.get("items", payload.get("results", [payload]))
    docs = []
    for i, record in enumerate(records):
        if not isinstance(record, dict):
            text = str(record)
            record_id = str(i)
        else:
            fields = text_fields or list(record.keys())
            text = "\n".join(f"{field}: {record.get(field, '')}" for field in fields if record.get(field) is not None)
            record_id = str(record.get(id_field, i)) if id_field else str(i)
        docs.append({"source_type": "api_record", "url": url, "title": f"API record {record_id}",
                     "body": text, "raw": json.dumps(record, ensure_ascii=False).encode(),
                     "content_type": "application/json", "record_id": record_id, "tags": tags or []})
    return {"source_type": "api_collection", "url": url, "records": docs,
            "raw": response.content, "content_type": "application/json"}

def fingerprint(source: dict) -> str:
    body = source.get("body", b"")
    if isinstance(body, str):
        body = body.encode("utf-8")
    return _hash(source["url"] + _hash(body.hex() if isinstance(body, bytes) else str(body)))
