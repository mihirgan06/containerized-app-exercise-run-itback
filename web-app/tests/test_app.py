"""Tests for the web API."""

from io import BytesIO
from unittest.mock import Mock, patch

from PIL import Image

import app


def image_bytes():
    """Return a tiny valid PNG."""
    data = BytesIO()
    Image.new("RGB", (2, 2), "red").save(data, "PNG")
    data.seek(0)
    return data


def test_health(client):
    assert client.get("/health").get_json() == {"status": "ok"}
    assert client.get("/").status_code == 200


def test_classify_success(client):
    response = Mock(ok=True, status_code=200)
    response.json.return_value = {"label": "tabby", "confidence": 0.9}
    with (
        patch.object(app, "save_capture"),
        patch.object(app.requests, "post", return_value=response),
    ):
        result = client.post(
            "/api/classify",
            data={"image": (image_bytes(), "cat.png"), "source": "upload"},
        )
    assert result.status_code == 200
    assert result.get_json()["label"] == "tabby"


def test_classify_rejects_missing_invalid_and_unsupported(client):
    assert client.post("/api/classify").status_code == 400
    invalid = client.post("/api/classify", data={"image": (BytesIO(b"bad"), "bad.jpg")})
    unsupported = client.post(
        "/api/classify", data={"image": (image_bytes(), "cat.gif")}
    )
    assert invalid.status_code == 400
    assert unsupported.status_code == 400


def test_classify_rejects_oversized(client):
    app.app.config["MAX_CONTENT_LENGTH"] = 10
    response = client.post("/api/classify", data={"image": (image_bytes(), "cat.png")})
    assert response.status_code == 413
    app.app.config["MAX_CONTENT_LENGTH"] = 10 * 1024 * 1024


def test_ml_and_database_errors(client):
    with patch.object(app, "save_capture", side_effect=app.PyMongoError):
        result = client.post(
            "/api/classify", data={"image": (image_bytes(), "cat.png")}
        )
    assert result.status_code == 503
    with (
        patch.object(app, "save_capture"),
        patch.object(app.requests, "post", side_effect=app.requests.RequestException),
    ):
        result = client.post(
            "/api/classify", data={"image": (image_bytes(), "cat.png")}
        )
    assert result.status_code == 503


def test_history_and_stats(client):
    with patch.object(app, "get_history", return_value=[{"label": "cat"}]):
        assert client.get("/api/history").get_json() == [{"label": "cat"}]
    with patch.object(app, "get_stats", return_value=[{"label": "cat", "count": 1}]):
        assert client.get("/api/stats").get_json()[0]["count"] == 1


def test_history_and_stats_database_errors(client):
    with patch.object(app, "get_history", side_effect=app.PyMongoError):
        assert client.get("/api/history").status_code == 503
    with patch.object(app, "get_stats", side_effect=app.PyMongoError):
        assert client.get("/api/stats").status_code == 503


def test_classify_rejects_empty_filename(client):
    """Verify that uploads without filenames are rejected."""
    response = client.post(
        "/api/classify",
        data={"image": (image_bytes(), "")},
    )
    assert response.status_code == 400
    assert response.get_json()["error"] == "Empty filename"


def test_classify_rejects_empty_image(client):
    """Verify that empty image files are rejected."""
    response = client.post(
        "/api/classify",
        data={"image": (BytesIO(b""), "empty.png")},
    )
    assert response.status_code == 400
    assert response.get_json()["error"] == "Empty image"


def test_classify_propagates_ml_error(client):
    """Verify that ML service errors reach the web client."""
    response = Mock(ok=False, status_code=400)
    response.json.return_value = {"error": "Invalid image"}

    with (
        patch.object(app, "save_capture"),
        patch.object(app.requests, "post", return_value=response),
    ):
        result = client.post(
            "/api/classify",
            data={"image": (image_bytes(), "cat.png")},
        )

    assert result.status_code == 400
    assert result.get_json() == {"error": "Invalid image"}


def test_classify_forwards_capture_metadata(client):
    """Verify that capture metadata matches the forwarded image."""
    image = image_bytes()
    original_data = image.getvalue()
    response = Mock(ok=True, status_code=200)
    response.json.return_value = {"label": "cat", "confidence": 0.95}

    with (
        patch.object(app, "save_capture") as save,
        patch.object(app.requests, "post", return_value=response) as post,
    ):
        result = client.post(
            "/api/classify",
            data={"image": (image, "cat.png"), "source": "webcam"},
        )

    assert result.status_code == 200
    save.assert_called_once()
    post.assert_called_once()

    capture = save.call_args.args[0]
    forwarded = post.call_args.kwargs

    assert capture["filename"] == "cat.png"
    assert capture["source"] == "webcam"
    assert capture["size_bytes"] == len(original_data)
    assert forwarded["data"]["capture_id"] == capture["capture_id"]
    assert forwarded["files"]["image"][1] == original_data
