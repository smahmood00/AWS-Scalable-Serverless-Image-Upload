from __future__ import annotations

import logging
import uuid
from datetime import datetime, timezone
from pathlib import Path
from typing import List, Optional

from src.models.image_model import ImageRecord, UploadMetadataResponse
from src.services.metadata_service import MetadataService
from src.utils.s3_client import S3Client
from src.utils.validators import validate_upload

logger = logging.getLogger(__name__)


class ImageService:
    def __init__(self):
        self.s3 = S3Client()
        self.metadata = MetadataService()

    # ── Phase 2 ───────────────────────────────────────────────────────────────

    def process_upload(self, *, filename: Optional[str], content_type: Optional[str]) -> dict:
        image_id = str(uuid.uuid4())
        return UploadMetadataResponse(
            image_id=image_id,
            filename=filename,
            content_type=content_type,
            status="received",
            message="Metadata recorded.",
        ).model_dump()

    # ── Phase 3–7 ─────────────────────────────────────────────────────────────

    def save_image(
        self,
        *,
        file_content: bytes,
        filename: str,
        content_type: str,
        user_id: str = "anonymous",
        title: Optional[str] = None,
        description: Optional[str] = None,
        tags: Optional[List[str]] = None,
    ) -> dict:
        error = validate_upload(filename, content_type, len(file_content))
        if error:
            return {"success": False, "error": error}

        image_id = str(uuid.uuid4())
        ext = Path(filename).suffix.lstrip(".").lower()
        date_path = datetime.now(timezone.utc).strftime("%Y/%m")
        s3_key = f"images/{date_path}/{image_id}.{ext}"

        # Phase 3 was: open(file_path, "wb").write(...)
        # Phase 7 is:  s3.upload(...)
        if not self.s3.upload(file_content, s3_key, content_type):
            return {"success": False, "error": "Failed to upload to storage"}

        record = ImageRecord(
            image_id=image_id,
            user_id=user_id,
            filename=filename,
            content_type=content_type,
            file_size=len(file_content),
            s3_key=s3_key,
            created_at=datetime.now(timezone.utc).isoformat(),
            title=title,
            description=description,
            tags=tags,
        )
        self.metadata.put(record.model_dump())
        logger.info(f"Uploaded to S3: {s3_key}")
        return {"success": True, "image": record}

    def get_image(self, image_id: str) -> dict:
        record = self.metadata.get(image_id)
        if not record:
            return {"success": False, "error": "Image not found"}

        image = ImageRecord(**record)
        image.download_url = self.s3.get_presigned_url(image.s3_key)
        return {"success": True, "image": image}

    def list_images(
        self,
        user_id: Optional[str] = None,
        tag: Optional[str] = None,
        limit: int = 20,
    ) -> dict:
        records = self.metadata.list_all(user_id=user_id, tag=tag, limit=limit)
        images = [ImageRecord(**r) for r in records]
        return {"success": True, "images": images, "total_count": len(images)}

    def delete_image(self, image_id: str, user_id: Optional[str] = None) -> dict:
        record = self.metadata.get(image_id)
        if not record:
            return {"success": False, "error": "Image not found"}
        if user_id and record.get("user_id") != user_id:
            return {"success": False, "error": "Unauthorized"}

        # Phase 3 was: os.remove(file_path)
        # Phase 7 is:  s3.delete(...)
        self.s3.delete(record["s3_key"])
        self.metadata.delete(image_id)
        logger.info(f"Deleted {image_id}")
        return {"success": True, "image_id": image_id, "message": "Image deleted"}
