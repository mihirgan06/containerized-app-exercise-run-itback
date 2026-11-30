from unittest.mock import Mock, patch

import database


def test_save_prediction():
    predictions = Mock()
    database.get_database.cache_clear()
    collections = {"predictions": predictions}
    with patch.object(database, "get_database", return_value=collections):
        database.save_prediction({"capture_id": "one", "label": "cat"})
    assert predictions.update_one.called


def test_save_prediction_upserts_correct_metadata():
    """Verify that prediction metadata is stored correctly."""
    predictions = Mock()
    prediction = {
        "capture_id": "capture-123",
        "label": "dog",
        "confidence": 0.95,
    }

    with patch.object(
        database, "get_database", return_value={"predictions": predictions}
    ):
        database.save_prediction(prediction)

    predictions.update_one.assert_called_once_with(
        {"capture_id": "capture-123"},
        {"$set": prediction},
        upsert=True,
    )


def test_get_database_uses_configured_uri(monkeypatch):
    """Verify that the configured MongoDB URI is used."""
    uri = "mongodb://localhost:27017"
    monkeypatch.setenv("MONGO_URI", uri)
    database.get_database.cache_clear()

    try:
        with patch.object(database, "MongoClient") as mongo:
            result = database.get_database()

            mongo.assert_called_once_with(uri, serverSelectionTimeoutMS=5000)
            mongo.return_value.__getitem__.assert_called_once_with("snapsense")
            assert result is mongo.return_value.__getitem__.return_value
    finally:
        database.get_database.cache_clear()
