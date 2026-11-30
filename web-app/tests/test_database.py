from unittest.mock import Mock, patch

import database


def test_capture_history_and_stats():
    captures, predictions = Mock(), Mock()
    database.get_database.cache_clear()
    collections = {"captures": captures, "predictions": predictions}
    with patch.object(database, "get_database", return_value=collections):
        database.save_capture({"capture_id": "one"})
        history = [{"label": "cat"}]
        predictions.find.return_value.sort.return_value.limit.return_value = history
        assert database.get_history() == history
        predictions.aggregate.return_value = [
            {"_id": "cat", "count": 2, "average_confidence": 0.85}
        ]
        assert database.get_stats() == [
            {"label": "cat", "count": 2, "average_confidence": 0.85}
        ]


def test_save_capture_upserts_metadata():
    """Verify that capture metadata is stored correctly."""
    captures = Mock()
    capture = {
        "capture_id": "capture-123",
        "filename": "cat.png",
        "source": "webcam",
        "size_bytes": 100,
    }

    with patch.object(database, "get_database", return_value={"captures": captures}):
        database.save_capture(capture)

    captures.update_one.assert_called_once_with(
        {"capture_id": "capture-123"},
        {"$set": capture},
        upsert=True,
    )


def test_get_database_uses_configured_uri(monkeypatch):
    """Verify MongoDB connection configuration."""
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


def test_history_returns_latest_predictions():
    """Verify history sorting and result limits."""
    predictions = Mock()
    predictions.find.return_value.sort.return_value.limit.return_value = []

    with patch.object(
        database, "get_database", return_value={"predictions": predictions}
    ):
        assert database.get_history() == []

    predictions.find.assert_called_once_with({}, {"_id": 0})
    predictions.find.return_value.sort.assert_called_once_with("predicted_at", -1)
    predictions.find.return_value.sort.return_value.limit.assert_called_once_with(100)


def test_stats_rounds_average_confidence():
    """Verify that statistics round confidence correctly."""
    predictions = Mock()
    predictions.aggregate.return_value = [
        {"_id": "dog", "count": 3, "average_confidence": 0.876543}
    ]

    with patch.object(
        database, "get_database", return_value={"predictions": predictions}
    ):
        result = database.get_stats()

    assert result == [{"label": "dog", "count": 3, "average_confidence": 0.8765}]
