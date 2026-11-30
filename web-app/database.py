"""Database operations for the SnapSense web application."""

import os
from functools import lru_cache

from pymongo import MongoClient


@lru_cache(maxsize=1)
def get_collection():
    """Return the shared detections collection."""
    uri = os.getenv("MONGO_URI", "mongodb://mongodb:27017")
    client = MongoClient(uri, serverSelectionTimeoutMS=5000)
    return client["snapsense"]["detections"]


def save_capture(capture):
    """Store metadata about a received image."""
    get_collection().update_one(
        {"capture_id": capture["capture_id"]},
        {"$set": capture},
        upsert=True,
    )


def get_history():
    """Return the 100 most recent completed classifications."""
    return list(
        get_collection()
        .find({"label": {"$exists": True}}, {"_id": 0})
        .sort("timestamp", -1)
        .limit(100)
    )


def get_stats():
    """Aggregate classification frequencies."""
    pipeline = [
        {"$match": {"label": {"$exists": True}}},
        {
            "$group": {
                "_id": "$label",
                "count": {"$sum": 1},
                "average_confidence": {"$avg": "$confidence"},
            }
        },
        {"$sort": {"count": -1}},
    ]

    results = list(get_collection().aggregate(pipeline))

    return [
        {
            "label": item["_id"],
            "count": item["count"],
            "average_confidence": round(
                item["average_confidence"], 4
            ),
        }
        for item in results
    ]