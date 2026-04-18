import logging
from typing import Optional

from dotenv import load_dotenv
from fastapi import FastAPI, File, Form, HTTPException, Path as FPath, Query, UploadFile
from fastapi.responses import JSONResponse
from mangum import Mangum

from src.models.image_model import DeleteResponse, ImageListResponse, ImageRecord
from src.services.image_service import ImageService

load_dotenv()

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

app = FastAPI(title="Image Upload Service", version="9.0.0")
image_service = ImageService()


@app.exception_handler(HTTPException)
async def http_exception_handler(request, exc):
    return JSONResponse(status_code=exc.status_code, content={"error": exc.detail})


@app.exception_handler(Exception)
async def general_exception_handler(request, exc):
    logger.error(f"Unhandled exception: {exc}")
    return JSONResponse(status_code=500, content={"error": "Internal server error"})


@app.get("/health")
async def health_check():
    return {"status": "ok", "phase": 9}


@app.post("/images", response_model=ImageRecord, status_code=201)
async def upload_image(
    file: UploadFile = File(...),
    user_id: str = Form(...),
    title: Optional[str] = Form(None),
    description: Optional[str] = Form(None),
    tags: Optional[str] = Form(None),
):
    file_content = await file.read()
    parsed_tags = [t.strip() for t in tags.split(",") if t.strip()] if tags else None

    result = image_service.save_image(
        file_content=file_content,
        filename=file.filename or "upload",
        content_type=file.content_type,
        user_id=user_id,
        title=title,
        description=description,
        tags=parsed_tags,
    )
    if not result["success"]:
        raise HTTPException(status_code=400, detail=result["error"])
    return result["image"]


@app.get("/images", response_model=ImageListResponse)
async def list_images(
    user_id: Optional[str] = Query(None),
    tag: Optional[str] = Query(None),
    limit: int = Query(default=20, ge=1, le=100),
):
    result = image_service.list_images(user_id=user_id, tag=tag, limit=limit)
    return ImageListResponse(images=result["images"], total_count=result["total_count"])


@app.get("/images/{image_id}", response_model=ImageRecord)
async def get_image(image_id: str = FPath(...)):
    result = image_service.get_image(image_id=image_id)
    if not result["success"]:
        raise HTTPException(status_code=404, detail=result["error"])
    return result["image"]


@app.delete("/images/{image_id}", response_model=DeleteResponse)
async def delete_image(
    image_id: str = FPath(...),
    user_id: Optional[str] = Query(None),
):
    result = image_service.delete_image(image_id=image_id, user_id=user_id)
    if not result["success"]:
        status = 403 if "Unauthorized" in result["error"] else 404
        raise HTTPException(status_code=status, detail=result["error"])
    return DeleteResponse(message=result["message"], image_id=result["image_id"])


handler = Mangum(app, lifespan="off")
