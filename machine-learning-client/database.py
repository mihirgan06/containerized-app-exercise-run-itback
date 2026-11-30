"""Database operations for the machine learning service."""

import os
from functools import lru_cache

from pymongo import MongoClient


@lru_cache(maxsize=1)
def get_collection():
    """Return the MongoDB detections collection."""
    uri = os.getenv("MONGO_URI", "mongodb://mongodb:27017")
    client = MongoClient(uri, serverSelectionTimeoutMS=5000)
    return client["snapsense"]["detections"]


def save_detection(detection):
    """Store a classification result in MongoDB."""
    collection = get_collection()

    collection.update_one(
        {"capture_id": detection["capture_id"]},
        {"$set": detection},
        upsert=True,
    )
