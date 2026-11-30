"""Tests for the ML client's HTTP API."""

import io

import pytest
from PIL import UnidentifiedImageError
from pymongo.errors import PyMongoError

import app as service


@pytest.fixture
def client():
    """Create a Flask test client."""
    service.app.config["TESTING"] = True
    return service.app.test_client()


def test_health(client):
    response = client.get("/health")

    assert response.status_code == 200
    assert response.get_json() == {"status": "ok"}


def test_predict_requires_image(client):
    response = client.post("/predict")

    assert response.status_code == 400
    assert response.get_json() == {"error": "No image provided"}


def test_predict_rejects_empty_filename(client):
    response = client.post(
        "/predict",
        data={"image": (io.BytesIO(b"image"), "")},
        content_type="multipart/form-data",
    )

    assert response.status_code == 400
    assert response.get_json() == {"error": "Empty filename"}


def test_predict_rejects_invalid_image(client, monkeypatch):
    def reject_image(_stream):
        raise UnidentifiedImageError("invalid image")

    monkeypatch.setattr(service, "classify_image", reject_image)

    response = client.post(
        "/predict",
        data={"image": (io.BytesIO(b"invalid"), "image.jpg")},
        content_type="multipart/form-data",
    )

    assert response.status_code == 400
    assert response.get_json() == {"error": "Invalid image"}


def test_predict_saves_result(client, monkeypatch):
    saved = []

    monkeypatch.setattr(
        service,
        "classify_image",
        lambda _stream: {"label": "cat", "confidence": 0.95},
    )
    monkeypatch.setattr(service, "save_detection", saved.append)

    response = client.post(
        "/predict",
        data={
            "image": (io.BytesIO(b"image"), "image.jpg"),
            "capture_id": "capture-123",
        },
        content_type="multipart/form-data",
    )

    assert response.status_code == 200
    result = response.get_json()
    assert result["capture_id"] == "capture-123"
    assert result["label"] == "cat"
    assert result["confidence"] == 0.95
    assert result["timestamp"]
    assert saved == [result]


def test_predict_generates_capture_id(client, monkeypatch):
    monkeypatch.setattr(
        service,
        "classify_image",
        lambda _stream: {"label": "dog", "confidence": 0.9},
    )
    monkeypatch.setattr(service, "save_detection", lambda _detection: None)

    response = client.post(
        "/predict",
        data={"image": (io.BytesIO(b"image"), "image.jpg")},
        content_type="multipart/form-data",
    )

    assert response.status_code == 200
    assert response.get_json()["capture_id"]


def test_predict_reports_database_failure(client, monkeypatch):
    def fail_to_save(_detection):
        raise PyMongoError("database unavailable")

    monkeypatch.setattr(
        service,
        "classify_image",
        lambda _stream: {"label": "cat", "confidence": 0.95},
    )
    monkeypatch.setattr(service, "save_detection", fail_to_save)

    response = client.post(
        "/predict",
        data={"image": (io.BytesIO(b"image"), "image.jpg")},
        content_type="multipart/form-data",
    )

    assert response.status_code == 503
    assert response.get_json() == {"error": "Database unavailable"}
