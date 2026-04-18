from src.services.image_service import ImageService

_PNG = (
    b"\x89PNG\r\n\x1a\n\x00\x00\x00\rIHDR\x00\x00\x00\x01"
    b"\x00\x00\x00\x01\x08\x02\x00\x00\x00\x90wS\xde\x00\x00"
    b"\x00\x0cIDATx\x9cc\xf8\x0f\x00\x00\x01\x01\x00\x05\x18"
    b"\xd8N\x00\x00\x00\x00IEND\xaeB`\x82"
)
FAKE_PNG = _PNG + b"\x00" * (1024 - len(_PNG) + 1)


def _save(svc, user_id="alice", tags=None):
    return svc.save_image(
        file_content=FAKE_PNG,
        filename="test.png",
        content_type="image/png",
        user_id=user_id,
        tags=tags,
    )


def test_process_upload_returns_stable_shape():
    svc = ImageService()
    out = svc.process_upload(filename="a.jpg", content_type="image/jpeg")
    assert out["status"] == "received"
    assert len(out["image_id"]) == 36


def test_process_upload_generates_unique_ids():
    svc = ImageService()
    a = svc.process_upload(filename="x.png", content_type="image/png")["image_id"]
    b = svc.process_upload(filename="x.png", content_type="image/png")["image_id"]
    assert a != b


def test_rejects_bad_mime():
    svc = ImageService()
    r = svc.save_image(file_content=FAKE_PNG, filename="doc.pdf",
                       content_type="application/pdf", user_id="alice")
    assert not r["success"]


# ── Phase 7 ───────────────────────────────────────────────────────────────────

def test_save_uploads_to_s3():
    svc = ImageService()
    r = _save(svc)
    assert r["success"]
    assert r["image"].s3_key.startswith("images/")


def test_save_unique_s3_keys():
    svc = ImageService()
    r1 = _save(svc)
    r2 = _save(svc)
    assert r1["image"].s3_key != r2["image"].s3_key


def test_get_returns_presigned_url():
    svc = ImageService()
    saved = _save(svc, tags=["nature"])
    result = svc.get_image(saved["image"].image_id)
    assert result["success"]
    assert result["image"].download_url is not None
    assert "images-test" in result["image"].download_url
    assert result["image"].tags == ["nature"]


def test_get_not_found():
    svc = ImageService()
    assert not svc.get_image("ghost")["success"]


def test_list_filter_by_user():
    svc = ImageService()
    r_alice = _save(svc, user_id="alice")
    r_bob = _save(svc, user_id="bob")

    ids = [img.image_id for img in svc.list_images(user_id="alice")["images"]]
    assert r_alice["image"].image_id in ids
    assert r_bob["image"].image_id not in ids


def test_list_filter_by_tag():
    svc = ImageService()
    r_nature = _save(svc, tags=["nature"])
    r_urban = _save(svc, tags=["urban"])

    ids = [img.image_id for img in svc.list_images(tag="nature")["images"]]
    assert r_nature["image"].image_id in ids
    assert r_urban["image"].image_id not in ids


def test_delete_removes_from_s3_and_metadata():
    svc = ImageService()
    saved = _save(svc)
    image_id = saved["image"].image_id

    result = svc.delete_image(image_id)
    assert result["success"]
    assert svc.metadata.get(image_id) is None


def test_delete_unauthorized():
    svc = ImageService()
    saved = _save(svc, user_id="alice")
    result = svc.delete_image(saved["image"].image_id, user_id="bob")
    assert not result["success"]
    assert "Unauthorized" in result["error"]
