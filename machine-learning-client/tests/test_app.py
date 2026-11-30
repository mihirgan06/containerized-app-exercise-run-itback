"""Tests for the ML service API."""

from io import BytesIO
from unittest.mock import patch

import app


def test_health(client):
    assert client.get("/health").get_json() == {"status": "ok"}


def test_predict_persists_metadata(client):
    result = {"label": "goldfish", "confidence": 0.87}
    with (
        patch.object(app, "validate_image"),
        patch.object(app, "classify_image", return_value=result),
        patch.object(app, "save_prediction") as save,
    ):
        response = client.post(
            "/predict",
            data={"image": (BytesIO(b"image"), "fish.jpg"), "capture_id": "capture-1"},
        )
    assert response.status_code == 200
    assert response.get_json()["capture_id"] == "capture-1"
    assert save.call_args.args[0]["label"] == "goldfish"


def test_predict_rejects_missing_or_invalid_image(client):
    assert client.post("/predict").status_code == 400
    with patch.object(app, "classify_image", side_effect=ValueError):
        response = client.post("/predict", data={"image": (BytesIO(b"bad"), "bad.jpg")})
    assert response.status_code == 400


def test_prediction_database_failure(client):
    result = {"label": "cat", "confidence": 0.5}
    with (
        patch.object(app, "validate_image"),
        patch.object(app, "classify_image", return_value=result),
        patch.object(app, "save_prediction", side_effect=app.PyMongoError),
    ):
        response = client.post(
            "/predict", data={"image": (BytesIO(b"image"), "cat.jpg")}
        )
    assert response.status_code == 503
