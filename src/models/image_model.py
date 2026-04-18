from pydantic import BaseModel
from typing import List, Optional


class UploadMetadataResponse(BaseModel):
    image_id: str
    filename: str | None
    content_type: str | None
    status: str
    message: str


class ImageRecord(BaseModel):
    image_id: str
    user_id: str
    filename: str
    content_type: str
    file_size: int
    s3_key: str
    created_at: str
    title: Optional[str] = None
    description: Optional[str] = None
    tags: Optional[List[str]] = None
    download_url: Optional[str] = None


class ImageListResponse(BaseModel):
    images: List[ImageRecord]
    total_count: int


class DeleteResponse(BaseModel):
    message: str
    image_id: str
