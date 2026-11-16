import boto3
from app import config

def put_bytes(data: bytes, key: str, content_type: str = "application/octet-stream") -> str:
    if not config.S3_BUCKET: return ""
    s3 = boto3.client("s3", region_name=config.AWS_REGION)
    full_key = f"{config.S3_RAW_PREFIX.rstrip('/')}/{key.lstrip('/')}"
    s3.put_object(Bucket=config.S3_BUCKET, Key=full_key, Body=data, ContentType=content_type)
    return f"s3://{config.S3_BUCKET}/{full_key}"

def put_raw(source: dict) -> str:
    raw = source.get("raw", source.get("body", b""))
    if isinstance(raw, str): raw = raw.encode("utf-8")
    import hashlib
    key = hashlib.sha256(source["url"].encode()).hexdigest()
    return put_bytes(raw, key, source.get("content_type", "application/octet-stream"))
