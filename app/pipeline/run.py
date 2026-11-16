import argparse, json
from pathlib import Path
from app.pipeline.ingest import ingest_file, ingest_url

def main():
    p=argparse.ArgumentParser(description="Ingest local files or configured external sources")
    p.add_argument("--config",default="config/sources.json")
    p.add_argument("--local",nargs="*")
    a=p.parse_args()
    if a.local:
        for f in a.local: print(ingest_file(f))
        return
    data=json.loads(Path(a.config).read_text(encoding="utf-8"))
    for s in data.get("sources",[]):
        try: print(ingest_url(s["url"],s.get("type","web"),s.get("tags"),s.get("text_fields"),s.get("id_field")))
        except Exception as e: print(f"FAILED {s.get('url')}: {type(e).__name__}: {e}")
if __name__=="__main__": main()
