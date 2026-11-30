"""Database operations for the machine learning service."""

import os
from functools import lru_cache

from pymongo import MongoClient


@lru_cache(maxsize=1)
def get_database():
    """Return the SnapSense database."""
    uri = os.getenv("MONGO_URI", "mongodb://mongodb:27017")
    client = MongoClient(uri, serverSelectionTimeoutMS=5000)
    return client["snapsense"]


def save_prediction(prediction):
    """Store a classification result in MongoDB."""
    collection = get_database()["predictions"]

    collection.update_one(
        {"capture_id": prediction["capture_id"]},
        {"$set": prediction},
        upsert=True,
    )
