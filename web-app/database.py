"""Database operations for the SnapSense web application."""

import os
from functools import lru_cache

from pymongo import MongoClient


@lru_cache(maxsize=1)
def get_database():
    """Return the SnapSense database."""
    uri = os.getenv("MONGO_URI", "mongodb://mongodb:27017")
    client = MongoClient(uri, serverSelectionTimeoutMS=5000)
    return client["snapsense"]


def save_capture(capture):
    """Store metadata about a received image."""
    get_database()["captures"].update_one(
        {"capture_id": capture["capture_id"]},
        {"$set": capture},
        upsert=True,
    )


def get_history():
    """Return the 100 most recent completed classifications."""
    return list(
        get_database()["predictions"]
        .find({}, {"_id": 0})
        .sort("predicted_at", -1)
        .limit(100)
    )


def get_stats():
    """Aggregate classification frequencies."""
    pipeline = [
        {
            "$group": {
                "_id": "$label",
                "count": {"$sum": 1},
                "average_confidence": {"$avg": "$confidence"},
            }
        },
        {"$sort": {"count": -1}},
    ]

    results = list(get_database()["predictions"].aggregate(pipeline))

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
