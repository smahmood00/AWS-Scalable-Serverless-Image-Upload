from pathlib import Path

ALLOWED_MIME_TYPES = {"image/jpeg", "image/png", "image/gif", "image/webp"}
ALLOWED_EXTENSIONS = {"jpg", "jpeg", "png", "gif", "webp"}
MAX_FILE_SIZE = 10 * 1024 * 1024  # 10 MB
MIN_FILE_SIZE = 1024               # 1 KB


def validate_upload(filename: str | None, content_type: str | None, size: int) -> str | None:
    """
    Returns an error message string if invalid, None if everything is fine.
    Centralising checks here keeps the service and route free of if-chains.
    """
    if not content_type or content_type not in ALLOWED_MIME_TYPES:
        return f"Unsupported file type '{content_type}'. Allowed: {', '.join(sorted(ALLOWED_MIME_TYPES))}"

    ext = Path(filename or "").suffix.lstrip(".").lower()
    if ext not in ALLOWED_EXTENSIONS:
        return f"Unsupported extension '.{ext}'. Allowed: {', '.join(sorted(ALLOWED_EXTENSIONS))}"

    if size < MIN_FILE_SIZE:
        return f"File too small ({size} bytes). Minimum is {MIN_FILE_SIZE} bytes."

    if size > MAX_FILE_SIZE:
        return f"File too large ({size} bytes). Maximum is {MAX_FILE_SIZE // (1024 * 1024)} MB."

    return None
