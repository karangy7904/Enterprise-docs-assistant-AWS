from io import BytesIO
from pypdf import PdfReader

def parse_source(source: dict) -> str:
    kind = source.get("source_type")
    body = source.get("body", "")
    if kind == "pdf":
        reader = PdfReader(BytesIO(body))
        return "\n\n".join(page.extract_text() or "" for page in reader.pages)
    if isinstance(body, bytes):
        return body.decode("utf-8", errors="ignore")
    return str(body)
