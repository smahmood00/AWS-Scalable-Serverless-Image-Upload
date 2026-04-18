import logging
import os

import boto3
from botocore.exceptions import ClientError

logger = logging.getLogger(__name__)


class S3Client:
    def __init__(self):
        self.bucket = os.getenv("AWS_BUCKET_NAME", "images-local")
        endpoint = os.getenv("AWS_ENDPOINT_URL") or None
        region = os.getenv("AWS_DEFAULT_REGION", "us-east-1")

        self.client = boto3.client("s3", region_name=region, endpoint_url=endpoint)
        self._ensure_bucket()

    def _ensure_bucket(self):
        try:
            self.client.head_bucket(Bucket=self.bucket)
            return
        except ClientError as e:
            code = e.response["Error"]["Code"]
            if code in ("403", "Forbidden"):
                return
            if code not in ("404", "NoSuchBucket"):
                raise

        try:
            self.client.create_bucket(Bucket=self.bucket)
            logger.info(f"Bucket '{self.bucket}' created")
        except ClientError as e:
            if e.response["Error"]["Code"] not in (
                "BucketAlreadyExists",
                "BucketAlreadyOwnedByYou",
                "AccessDenied",
            ):
                raise

    def upload(self, file_content: bytes, key: str, content_type: str) -> bool:
        try:
            self.client.put_object(Bucket=self.bucket, Key=key, Body=file_content, ContentType=content_type)
            return True
        except ClientError as e:
            logger.error(f"S3 upload failed: {e}")
            return False

    def get_presigned_url(self, key: str, expires_in: int = 3600) -> str | None:
        try:
            return self.client.generate_presigned_url(
                "get_object",
                Params={"Bucket": self.bucket, "Key": key},
                ExpiresIn=expires_in,
            )
        except ClientError as e:
            logger.error(f"Presigned URL failed: {e}")
            return None

    def delete(self, key: str) -> bool:
        try:
            self.client.delete_object(Bucket=self.bucket, Key=key)
            return True
        except ClientError as e:
            logger.error(f"S3 delete failed: {e}")
            return False
