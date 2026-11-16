import time
import boto3
from opensearchpy import OpenSearch, RequestsHttpConnection, AWSV4SignerAuth
from langchain_aws import BedrockEmbeddings
from app import config

_embeddings = BedrockEmbeddings(model_id=config.EMBED_MODEL, region_name=config.AWS_REGION)

def _client():
    if not config.OPENSEARCH_URL:
        raise RuntimeError("Set OPENSEARCH_URL in .env")
    host = config.OPENSEARCH_URL.replace("https://", "").replace("http://", "").rstrip("/")
    creds = boto3.Session().get_credentials()
    if creds is None:
        raise RuntimeError("AWS credentials not found. Run aws configure or use an IAM role.")
    auth = AWSV4SignerAuth(creds, config.AWS_REGION, config.OPENSEARCH_SERVICE)
    return OpenSearch(
        hosts=[{"host": host, "port": 443}],
        http_auth=auth,
        use_ssl=True,
        verify_certs=True,
        connection_class=RequestsHttpConnection,
        timeout=60,
        max_retries=3,
        retry_on_timeout=True
    )

def create_index():
    c = _client()
    if c.indices.exists(index=config.OPENSEARCH_INDEX):
        return
    body = {
        "settings": {"index": {"knn": True}},
        "mappings": {
            "properties": {
                "chunk_id": {"type": "keyword"},
                "text": {"type": "text"},
                "metadata": {"type": "object", "enabled": True},
                "embedding": {
                    "type": "knn_vector",
                    "dimension": config.EMBEDDING_DIMENSION,
                    "method": {"name": "hnsw", "space_type": "cosinesimil", "engine": "faiss"}
                }
            }
        }
    }
    c.indices.create(index=config.OPENSEARCH_INDEX, body=body)

def index_chunks(chunks):
    c = _client()
    vectors = _embeddings.embed_documents([x["text"] for x in chunks])
    doc_ids = []
    for item, vec in zip(chunks, vectors):
        for attempt in range(3):
            try:
                if config.OPENSEARCH_SERVICE == "aoss":
                    res = c.index(index=config.OPENSEARCH_INDEX, body={**item, "embedding": vec})
                else:
                    res = c.index(index=config.OPENSEARCH_INDEX, id=item["chunk_id"], body={**item, "embedding": vec})
                if res and "_id" in res:
                    doc_ids.append(res["_id"])
                break
            except Exception as e:
                if attempt == 2:
                    raise e
                time.sleep(2)
        time.sleep(0.2)
    try:
        c.indices.refresh(index=config.OPENSEARCH_INDEX)
    except Exception:
        pass
    return doc_ids

def search(query, k=None, session_id=None):
    k = k or config.TOP_K
    vector = _embeddings.embed_query(query)
    knn_body = {"vector": vector, "k": k}
    if session_id:
        knn_body["filter"] = {
            "term": {"metadata.session_id.keyword": session_id}
        }
    body = {"size": k, "query": {"knn": {"embedding": knn_body}}}
    for attempt in range(3):
        try:
            res = _client().search(index=config.OPENSEARCH_INDEX, body=body)
            return [{**h["_source"], "score": h["_score"]} for h in res["hits"]["hits"]]
        except Exception as e:
            if attempt == 2:
                raise e
            time.sleep(1.5)
    return []

def delete_session(session_id):
    if not session_id:
        return 0
    c = _client()
    query = {
        "size": 1000,
        "_source": False,
        "query": {"term": {"metadata.session_id.keyword": session_id}}
    }
    try:
        res = c.search(index=config.OPENSEARCH_INDEX, body=query)
        hits = res.get("hits", {}).get("hits", [])
        deleted = 0
        for h in hits:
            try:
                c.delete(index=config.OPENSEARCH_INDEX, id=h["_id"])
                deleted += 1
            except Exception:
                pass
        return deleted
    except Exception as e:
        print(f"Error deleting session {session_id}: {e}")
        return 0

def cleanup_expired_sessions(max_age_seconds=3600):
    c = _client()
    cutoff = time.time() - max_age_seconds
    query = {
        "size": 1000,
        "_source": False,
        "query": {"range": {"metadata.created_at": {"lt": cutoff}}}
    }
    try:
        res = c.search(index=config.OPENSEARCH_INDEX, body=query)
        hits = res.get("hits", {}).get("hits", [])
        deleted = 0
        for h in hits:
            try:
                c.delete(index=config.OPENSEARCH_INDEX, id=h["_id"])
                deleted += 1
            except Exception:
                pass
        return deleted
    except Exception:
        return 0
