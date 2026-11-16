from __future__ import annotations
import hashlib, mimetypes, time
from pathlib import Path
from langchain_core.documents import Document
from langchain_text_splitters import RecursiveCharacterTextSplitter
from pypdf import PdfReader
from bs4 import BeautifulSoup
from app import config
from app.pipeline.connectors import fetch_web, fetch_pdf, fetch_api, fetch_rss, discover_sitemap
from app.pipeline.storage import put_raw
from app.pipeline.opensearch_store import index_chunks

_SPLITTER = RecursiveCharacterTextSplitter(chunk_size=config.CHUNK_SIZE, chunk_overlap=config.CHUNK_OVERLAP,
                                           separators=["\n\n", "\n", ". ", " ", ""])

def _extract_file(path: Path) -> str:
    suffix = path.suffix.lower()
    if suffix == ".pdf":
        reader = PdfReader(str(path))
        return "\n".join((p.extract_text() or "") for p in reader.pages)
    raw = path.read_text(encoding="utf-8", errors="ignore")
    if suffix in {".html", ".htm"}:
        soup = BeautifulSoup(raw, "html.parser")
        for tag in soup(["script", "style", "nav", "footer", "header"]): tag.decompose()
        return soup.get_text("\n", strip=True)
    return raw

def _index_text(text: str, *, source_url: str, title: str, source_type: str,
                tags=None, raw_s3_uri="", page=None, last_modified=None, version="",
                session_id: str = None) -> int:
    text = " ".join(text.replace("\x00", " ").split())
    if not text:
        return 0
    doc = Document(page_content=text, metadata={
        "source_url": source_url, "title": title, "source_type": source_type,
        "tags": tags or [], "raw_s3_uri": raw_s3_uri,
        "last_modified": last_modified or "", "version": version or "",
        "page": page if page is not None else -1,
        "session_id": session_id or "default",
        "created_at": time.time(),
    })
    chunks = _SPLITTER.split_documents([doc])
    source_id = hashlib.sha256(f"{source_url}:{session_id or ''}".encode()).hexdigest()[:16]
    rows = []
    for i, chunk in enumerate(chunks):
        md = dict(chunk.metadata)
        chunk_id = f"{source_id}-{i}"
        rows.append({"chunk_id": chunk_id, "text": chunk.page_content, "metadata": md})
    if rows:
        index_chunks(rows)
    return len(rows)

def ingest_file(file_path: str, session_id: str = None) -> dict:
    path = Path(file_path)
    if not path.exists(): raise FileNotFoundError(path)
    if path.suffix.lower() not in {".pdf", ".txt", ".md", ".markdown", ".html", ".htm"}:
        raise ValueError("Supported files: PDF, TXT, Markdown and HTML")
    text = _extract_file(path)
    raw_uri = ""
    if config.S3_BUCKET:
        from app.pipeline.storage import put_bytes
        prefix = f"uploads/{session_id}/{path.name}" if session_id else f"uploads/{path.name}"
        raw_uri = put_bytes(path.read_bytes(), prefix, mimetypes.guess_type(path.name)[0] or "application/octet-stream")
    count = _index_text(text, source_url=f"file://{path.resolve()}", title=path.name,
                        source_type=path.suffix.lower().lstrip("."), tags=["uploaded"], raw_s3_uri=raw_uri,
                        session_id=session_id)
    return {"source": path.name, "chunks_indexed": count, "raw_s3_uri": raw_uri, "session_id": session_id}

def ingest_url(url: str, kind: str = "web", tags=None, text_fields=None, id_field=None, session_id: str = None) -> dict:
    tags = tags or ["external"]
    if kind == "web": sources = [fetch_web(url, tags)]
    elif kind == "pdf": sources = [fetch_pdf(url, tags)]
    elif kind == "rss": sources = fetch_rss(url, config.RSS_MAX_ITEMS)
    elif kind == "sitemap": sources = [fetch_web(u, tags) for u in discover_sitemap(url, config.SITEMAP_MAX_URLS)]
    elif kind == "api": sources = fetch_api(url, text_fields, id_field, tags).get("records", [])
    else: raise ValueError("kind must be web, pdf, rss, sitemap or api")
    total = 0
    for source in sources:
        raw_uri = ""
        if config.S3_BUCKET:
            from app.pipeline.storage import put_bytes
            raw = source.get("raw", source.get("body", b""))
            if isinstance(raw, str): raw = raw.encode()
            prefix = f"external/{session_id}/{hashlib.sha256(source['url'].encode()).hexdigest()[:20]}" if session_id else f"external/{hashlib.sha256(source['url'].encode()).hexdigest()[:20]}"
            raw_uri = put_bytes(raw, prefix, source.get("content_type", "application/octet-stream"))
        body = source.get("body", "")
        if isinstance(body, bytes):
            import tempfile
            from pypdf import PdfReader
            with tempfile.NamedTemporaryFile(suffix=".pdf") as tmp:
                tmp.write(body); tmp.flush()
                body = "\n".join((p.extract_text() or "") for p in PdfReader(tmp.name).pages)
        total += _index_text(str(body), source_url=source["url"], title=source.get("title", source["url"]),
                             source_type=source.get("source_type", kind), tags=source.get("tags", tags),
                             raw_s3_uri=raw_uri, last_modified=source.get("last_modified"),
                             session_id=session_id)
        time.sleep(0.15)
    return {"url": url, "documents_processed": len(sources), "chunks_indexed": total, "session_id": session_id}
