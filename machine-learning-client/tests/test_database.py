"""Tests for MongoDB collection selection and writes."""

from unittest.mock import MagicMock

import database


def test_get_collection_uses_configured_uri(monkeypatch):
    client = MagicMock()
    mongo_client = MagicMock(return_value=client)
    monkeypatch.setenv("MONGO_URI", "mongodb://example:27017")
    monkeypatch.setattr(database, "MongoClient", mongo_client)
    database.get_collection.cache_clear()

    try:
        collection = database.get_collection()

        mongo_client.assert_called_once_with(
            "mongodb://example:27017",
            serverSelectionTimeoutMS=5000,
        )
        assert collection is client["snapsense"]["detections"]
        assert database.get_collection() is collection
        mongo_client.assert_called_once()
    finally:
        database.get_collection.cache_clear()


def test_save_detection_upserts_by_capture_id(monkeypatch):
    collection = MagicMock()
    monkeypatch.setattr(database, "get_collection", lambda: collection)
    detection = {"capture_id": "capture-123", "label": "cat"}

    database.save_detection(detection)

    collection.update_one.assert_called_once_with(
        {"capture_id": "capture-123"},
        {"$set": detection},
        upsert=True,
    )
