from app.pipeline.opensearch_store import create_index

def ensure_index(): create_index()
if __name__ == "__main__":
    ensure_index(); print("OpenSearch index is ready")
