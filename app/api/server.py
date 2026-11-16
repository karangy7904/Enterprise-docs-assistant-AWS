from fastapi import FastAPI, UploadFile, File, HTTPException
from pydantic import BaseModel, HttpUrl
from pathlib import Path
import tempfile
from app.agent.graph import ask
from app.pipeline.ingest import ingest_file, ingest_url
from app.pipeline.setup_opensearch import ensure_index
from app.pipeline.opensearch_store import delete_session

app = FastAPI(title="Enterprise Documentation Q&A Assistant", version="1.0.0")

class Question(BaseModel):
    question: str
    session_id: str | None = None

class URLSource(BaseModel):
    url: HttpUrl
    kind: str = "web"
    tags: list[str] = []
    text_fields: list[str] | None = None
    id_field: str | None = None
    session_id: str | None = None

@app.on_event("startup")
def startup():
    try:
        ensure_index()
    except Exception as e:
        print(f"OpenSearch startup check skipped/failed: {e}")

@app.get("/health")
def health():
    return {"status": "ok"}

@app.post("/ask")
def ask_api(body: Question):
    try:
        return ask(body.question, session_id=body.session_id)
    except Exception as e:
        raise HTTPException(500, str(e))

@app.post("/ingest/url")
def ingest_url_api(body: URLSource):
    try:
        return ingest_url(str(body.url), body.kind, body.tags, body.text_fields, body.id_field, session_id=body.session_id)
    except Exception as e:
        raise HTTPException(400, str(e))

@app.post("/ingest/file")
async def ingest_file_api(file: UploadFile = File(...), session_id: str | None = None):
    suffix = Path(file.filename or "upload.txt").suffix.lower()
    if suffix not in {".pdf", ".txt", ".md", ".markdown", ".html", ".htm"}:
        raise HTTPException(400, "Supported: PDF, TXT, MD, HTML")
    try:
        with tempfile.NamedTemporaryFile(suffix=suffix, delete=False) as tmp:
            tmp.write(await file.read())
            path = tmp.name
        return ingest_file(path, session_id=session_id)
    except Exception as e:
        raise HTTPException(400, str(e))

@app.delete("/session/{session_id}")
def delete_session_api(session_id: str):
    try:
        deleted = delete_session(session_id)
        return {"status": "deleted", "session_id": session_id, "chunks_deleted": deleted}
    except Exception as e:
        raise HTTPException(500, str(e))
