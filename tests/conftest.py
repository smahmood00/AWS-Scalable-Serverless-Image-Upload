"""
Tests use moto (in-memory AWS mock) for speed — no Docker/LocalStack needed.
LocalStack is used only for running the real app via `docker compose up`.
"""
import atexit
import os

import boto3
import pytest
from moto import mock_aws

# Fake AWS credentials — set BEFORE any app module imports boto3
os.environ["AWS_ACCESS_KEY_ID"] = "test"
os.environ["AWS_SECRET_ACCESS_KEY"] = "test"
os.environ["AWS_DEFAULT_REGION"] = "us-east-1"
os.environ["AWS_BUCKET_NAME"] = "images-test"
# Empty string prevents .env from restoring the LocalStack URL
os.environ["AWS_ENDPOINT_URL"] = ""

# Start moto at module-level so it's active when test modules import main.py
_mock = mock_aws()
_mock.start()
boto3.client("s3", region_name="us-east-1").create_bucket(Bucket="images-test")
atexit.register(_mock.stop)


@pytest.fixture(autouse=True)
def clean_between_tests():
    """Empty the bucket and metadata.json before each test."""
    s3 = boto3.client("s3", region_name="us-east-1")
    objects = s3.list_objects_v2(Bucket="images-test").get("Contents", [])
    if objects:
        s3.delete_objects(
            Bucket="images-test",
            Delete={"Objects": [{"Key": o["Key"]} for o in objects]},
        )

    from pathlib import Path
    Path("metadata.json").write_text("{}")
    yield
