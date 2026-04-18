import json
import logging
from pathlib import Path
from typing import Optional

logger = logging.getLogger(__name__)

DB_FILE = Path("metadata.json")


class MetadataService:
    """
    Persists image records to a local JSON file.

    Structure of metadata.json:
        {
            "<image_id>": { ...ImageRecord fields... },
            ...
        }

    image_id is the primary key — the same role partition key plays in DynamoDB.
    Phase 8 swaps this class out for a DynamoDB client; the interface stays identical.
    """

    def _load(self) -> dict:
        if not DB_FILE.exists():
            return {}
        with open(DB_FILE) as f:
            return json.load(f)

    def _save(self, db: dict) -> None:
        with open(DB_FILE, "w") as f:
            json.dump(db, f, indent=2)

    def put(self, record: dict) -> None:
        db = self._load()
        db[record["image_id"]] = record
        self._save(db)
        logger.info(f"Stored metadata for {record['image_id']}")

    def get(self, image_id: str) -> Optional[dict]:
        return self._load().get(image_id)

    def delete(self, image_id: str) -> bool:
        db = self._load()
        if image_id not in db:
            return False
        del db[image_id]
        self._save(db)
        return True

    def list_all(
        self,
        user_id: Optional[str] = None,
        tag: Optional[str] = None,
        limit: int = 20,
    ) -> list:
        records = list(self._load().values())

        if user_id:
            records = [r for r in records if r.get("user_id") == user_id]

        if tag:
            records = [r for r in records if tag in (r.get("tags") or [])]

        # newest first
        records.sort(key=lambda r: r.get("created_at", ""), reverse=True)

        return records[:limit]
