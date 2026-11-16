import pytest
from app import config
from app.pipeline.ingest import _extract_file, _SPLITTER
from pathlib import Path
from fastapi.testclient import TestClient
from app.api.server import app

def test_config_defaults():
    assert config.EMBEDDING_DIMENSION == 1024
    assert config.TOP_K >= 1
    assert config.CHUNK_SIZE > 0
    assert config.CHUNK_OVERLAP >= 0

def test_text_splitter():
    text = "This is a test paragraph for chunking. " * 30
    chunks = _SPLITTER.split_text(text)
    assert len(chunks) >= 1
    for chunk in chunks:
        assert len(chunk) <= config.CHUNK_SIZE + 50

def test_api_health():
    client = TestClient(app)
    response = client.get("/health")
    assert response.status_code == 200
    assert response.json() == {"status": "ok"}
