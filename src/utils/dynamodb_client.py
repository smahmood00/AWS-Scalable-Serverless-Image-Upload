import logging
import os
from typing import Optional

import boto3
from boto3.dynamodb.conditions import Attr, Key
from botocore.exceptions import ClientError

logger = logging.getLogger(__name__)


class DynamoDBClient:
    def __init__(self):
        self.table_name = os.getenv("DYNAMODB_TABLE_NAME", "ImageMetadata")
        endpoint = os.getenv("AWS_ENDPOINT_URL") or None
        region = os.getenv("AWS_DEFAULT_REGION", "us-east-1")

        self.dynamodb = boto3.resource("dynamodb", region_name=region, endpoint_url=endpoint)
        self.table = self.dynamodb.Table(self.table_name)

    def put(self, item: dict) -> bool:
        try:
            self.table.put_item(Item=item)
            return True
        except ClientError as e:
            logger.error(f"DynamoDB put failed: {e}")
            return False

    def get(self, image_id: str) -> Optional[dict]:
        try:
            return self.table.get_item(Key={"image_id": image_id}).get("Item")
        except ClientError as e:
            logger.error(f"DynamoDB get failed: {e}")
            return None

    def delete(self, image_id: str) -> bool:
        try:
            self.table.delete_item(Key={"image_id": image_id})
            return True
        except ClientError as e:
            logger.error(f"DynamoDB delete failed: {e}")
            return False

    def query_by_user(self, user_id: str, limit: int = 20) -> list:
        try:
            response = self.table.query(
                IndexName="UserIndex",
                KeyConditionExpression=Key("user_id").eq(user_id),
                Limit=limit,
                ScanIndexForward=False,
            )
            return response.get("Items", [])
        except ClientError as e:
            logger.error(f"DynamoDB query_by_user failed: {e}")
            return []

    def scan_all(self, tag: Optional[str] = None, limit: int = 20) -> list:
        try:
            kwargs = {"Limit": limit}
            if tag:
                kwargs["FilterExpression"] = Attr("tags").contains(tag)
            response = self.table.scan(**kwargs)
            return response.get("Items", [])
        except ClientError as e:
            logger.error(f"DynamoDB scan failed: {e}")
            return []
