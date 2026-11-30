"""Flask web application for the SnapSense dashboard."""

import os
from datetime import datetime, timezone
from io import BytesIO
from uuid import uuid4

import requests
from flask import Flask, jsonify, render_template, request
from PIL import Image, UnidentifiedImageError
from pymongo.errors import PyMongoError

from database import get_history, get_stats, save_capture

app = Flask(__name__)
app.config["MAX_CONTENT_LENGTH"] = 10 * 1024 * 1024

ML_SERVICE_URL = os.getenv(
    "ML_URL",
    "http://ml-client:5001",
)

ALLOWED_EXTENSIONS = {"jpg", "jpeg", "png", "webp"}


@app.get("/")
def index():
    """Render the dashboard."""
    return render_template("index.html")


@app.get("/health")
def health():
    """Return the web service health status."""
    return jsonify({"status": "ok"})


@app.post("/api/classify")
def classify():  # pylint: disable=too-many-return-statements
    """Receive an image and forward it to the ML service."""
    if "image" not in request.files:
        return jsonify({"error": "No image provided"}), 400

    image = request.files["image"]

    if not image.filename:
        return jsonify({"error": "Empty filename"}), 400

    extension = image.filename.rsplit(".", 1)[-1].lower()

    if extension not in ALLOWED_EXTENSIONS:
        return jsonify({"error": "Unsupported file type"}), 400

    capture_id = str(uuid4())
    image_data = image.read()

    if not image_data:
        return jsonify({"error": "Empty image"}), 400

    if len(image_data) > app.config["MAX_CONTENT_LENGTH"]:
        return jsonify({"error": "Image exceeds upload limit"}), 413

    try:
        with Image.open(BytesIO(image_data)) as uploaded_image:
            uploaded_image.verify()
    except (UnidentifiedImageError, OSError):
        return jsonify({"error": "Invalid image"}), 400

    capture = {
        "capture_id": capture_id,
        "filename": image.filename,
        "size_bytes": len(image_data),
        "source": request.form.get("source", "upload"),
        "received_at": datetime.now(timezone.utc).isoformat(),
    }

    try:
        save_capture(capture)
    except PyMongoError:
        return jsonify({"error": "Database unavailable"}), 503

    try:
        response = requests.post(
            f"{ML_SERVICE_URL}/predict",
            files={
                "image": (
                    image.filename,
                    image_data,
                    image.mimetype,
                )
            },
            data={"capture_id": capture_id},
            timeout=60,
        )

        payload = response.json()
        if not response.ok:
            return jsonify(payload), response.status_code
        return jsonify(payload), 200

    except (requests.RequestException, ValueError):
        return jsonify({"error": "ML service unavailable"}), 503


@app.get("/api/history")
def history():
    """Return previous classifications."""
    try:
        return jsonify(get_history())
    except PyMongoError:
        return jsonify({"error": "Database unavailable"}), 503


@app.get("/api/stats")
def stats():
    """Return classification statistics."""
    try:
        return jsonify(get_stats())
    except PyMongoError:
        return jsonify({"error": "Database unavailable"}), 503


@app.errorhandler(413)
def file_too_large(_error):
    """Handle oversized uploads."""
    return jsonify({"error": "Image exceeds upload limit"}), 413


if __name__ == "__main__":
    app.run(host="0.0.0.0", port=5000)
