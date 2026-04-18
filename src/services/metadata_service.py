import logging
from typing import Optional

from src.utils.dynamodb_client import DynamoDBClient

logger = logging.getLogger(__name__)


class MetadataService:
    def __init__(self):
        self.db = DynamoDBClient()

    def put(self, record: dict) -> None:
        self.db.put(record)
        logger.info(f"Stored metadata for {record['image_id']}")

    def get(self, image_id: str) -> Optional[dict]:
        return self.db.get(image_id)

    def delete(self, image_id: str) -> bool:
        return self.db.delete(image_id)

    def list_all(
        self,
        user_id: Optional[str] = None,
        tag: Optional[str] = None,
        limit: int = 20,
    ) -> list:
        if user_id:
            records = self.db.query_by_user(user_id=user_id, limit=limit)
            if tag:
                records = [r for r in records if tag in (r.get("tags") or [])]
            return records

        records = self.db.scan_all(tag=tag, limit=limit)
        records.sort(key=lambda r: r.get("created_at", ""), reverse=True)
        return records[:limit]
