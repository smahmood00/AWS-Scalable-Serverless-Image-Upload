from io import BytesIO
from fastapi.testclient import TestClient
from src.main import app

client = TestClient(app)

_PNG = (
    b"\x89PNG\r\n\x1a\n\x00\x00\x00\rIHDR\x00\x00\x00\x01"
    b"\x00\x00\x00\x01\x08\x02\x00\x00\x00\x90wS\xde\x00\x00"
    b"\x00\x0cIDATx\x9cc\xf8\x0f\x00\x00\x01\x01\x00\x05\x18"
    b"\xd8N\x00\x00\x00\x00IEND\xaeB`\x82"
)
FAKE_PNG = _PNG + b"\x00" * (1024 - len(_PNG) + 1)


def _upload(user_id="alice", tags=None):
    data = {"user_id": user_id}
    if tags:
        data["tags"] = tags
    return client.post(
        "/images",
        files={"file": ("photo.png", BytesIO(FAKE_PNG), "image/png")},
        data=data,
    )


def test_health():
    r = client.get("/health")
    assert r.status_code == 200
    assert r.json()["phase"] == 9


def test_upload_returns_s3_key():
    r = _upload(tags="nature,green")
    assert r.status_code == 201
    data = r.json()
    assert data["user_id"] == "alice"
    assert data["tags"] == ["nature", "green"]
    assert data["s3_key"].startswith("images/")


def test_upload_rejects_non_image():
    r = client.post(
        "/images",
        files={"file": ("doc.pdf", BytesIO(b"x" * 2000), "application/pdf")},
        data={"user_id": "alice"},
    )
    assert r.status_code == 400


def test_get_returns_presigned_url():
    data = _upload().json()
    r = client.get(f"/images/{data['image_id']}")
    assert r.status_code == 200
    assert r.json()["download_url"] is not None


def test_get_not_found():
    assert client.get("/images/ghost-id").status_code == 404


def test_list_filter_by_user():
    r_alice = _upload(user_id="alice").json()
    r_bob = _upload(user_id="bob").json()

    ids = [img["image_id"] for img in client.get("/images", params={"user_id": "alice"}).json()["images"]]
    assert r_alice["image_id"] in ids
    assert r_bob["image_id"] not in ids


def test_list_filter_by_tag():
    r_nature = _upload(tags="nature").json()
    r_urban = _upload(tags="urban").json()

    ids = [img["image_id"] for img in client.get("/images", params={"tag": "nature"}).json()["images"]]
    assert r_nature["image_id"] in ids
    assert r_urban["image_id"] not in ids


def test_delete_success():
    data = _upload(user_id="alice").json()
    r = client.delete(f"/images/{data['image_id']}", params={"user_id": "alice"})
    assert r.status_code == 200
    assert client.get(f"/images/{data['image_id']}").status_code == 404


def test_delete_unauthorized():
    data = _upload(user_id="alice").json()
    r = client.delete(f"/images/{data['image_id']}", params={"user_id": "bob"})
    assert r.status_code == 403


def test_delete_not_found():
    assert client.delete("/images/ghost-id").status_code == 404
