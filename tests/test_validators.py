from src.utils.validators import validate_upload, MIN_FILE_SIZE, MAX_FILE_SIZE

VALID_PNG_BYTES = b"x" * MIN_FILE_SIZE  # correct size, checked by content_type only


def test_valid_upload():
    assert validate_upload("photo.png", "image/png", MIN_FILE_SIZE) is None


def test_rejects_pdf_mime():
    assert validate_upload("doc.pdf", "application/pdf", MIN_FILE_SIZE) is not None


def test_rejects_bad_extension():
    assert validate_upload("photo.bmp", "image/png", MIN_FILE_SIZE) is not None


def test_rejects_file_too_small():
    assert validate_upload("photo.png", "image/png", MIN_FILE_SIZE - 1) is not None


def test_rejects_file_too_large():
    assert validate_upload("photo.png", "image/png", MAX_FILE_SIZE + 1) is not None


def test_rejects_missing_content_type():
    assert validate_upload("photo.png", None, MIN_FILE_SIZE) is not None


def test_all_allowed_types_pass():
    for mime, ext in [
        ("image/jpeg", "photo.jpg"),
        ("image/png", "photo.png"),
        ("image/gif", "photo.gif"),
        ("image/webp", "photo.webp"),
    ]:
        assert validate_upload(ext, mime, MIN_FILE_SIZE) is None
