import boto3
from app import config

session = boto3.Session(region_name=config.AWS_REGION)
s3 = session.client("s3")
bedrock = session.client("bedrock-runtime")
