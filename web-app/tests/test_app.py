"""Tests for the web API."""

from io import BytesIO
from pathlib import Path
import sys
from unittest.mock import Mock, patch

from PIL import Image

sys.path.insert(0, str(Path(__file__).parents[1]))
import app  # pylint: disable=wrong-import-position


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
    with patch.object(app, "save_capture"), patch.object(
        app.requests, "post", return_value=response
    ):
        result = client.post(
            "/api/classify",
            data={"image": (image_bytes(), "cat.png"), "source": "upload"},
        )
    assert result.status_code == 200
    assert result.get_json()["label"] == "tabby"


def test_classify_rejects_missing_invalid_and_unsupported(client):
    assert client.post("/api/classify").status_code == 400
    assert (
        client.post("/api/classify", data={"image": (BytesIO(b"bad"), "bad.jpg")}).status_code
        == 400
    )
    assert (
        client.post("/api/classify", data={"image": (image_bytes(), "cat.gif")}).status_code
        == 400
    )


def test_classify_rejects_oversized(client):
    app.app.config["MAX_CONTENT_LENGTH"] = 10
    response = client.post("/api/classify", data={"image": (image_bytes(), "cat.png")})
    assert response.status_code == 413
    app.app.config["MAX_CONTENT_LENGTH"] = 10 * 1024 * 1024


def test_ml_and_database_errors(client):
    with patch.object(app, "save_capture", side_effect=app.PyMongoError):
        assert (
            client.post("/api/classify", data={"image": (image_bytes(), "cat.png")}).status_code
            == 503
        )
    with patch.object(app, "save_capture"), patch.object(
        app.requests, "post", side_effect=app.requests.RequestException
    ):
        assert (
            client.post("/api/classify", data={"image": (image_bytes(), "cat.png")}).status_code
            == 503
        )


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
