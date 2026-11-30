"""Internal API for the SnapSense machine learning service."""

from datetime import datetime, timezone
from uuid import uuid4

from flask import Flask, jsonify, request
from PIL import UnidentifiedImageError
from pymongo.errors import PyMongoError

from classifier import classify_image
from database import save_prediction
from image_validation import ImageValidationError, validate_image

app = Flask(__name__)
app.config["MAX_CONTENT_LENGTH"] = 10 * 1024 * 1024


@app.get("/health")
def health():
    """Return the service health status."""
    return jsonify({"status": "ok"})


@app.post("/predict")
def predict():
    """Classify an uploaded image and store the result."""
    if "image" not in request.files:
        return jsonify({"error": "No image provided"}), 400

    image = request.files["image"]

    if not image.filename:
        return jsonify({"error": "Empty filename"}), 400

    try:
        validate_image(image)
        result = classify_image(image.stream)
    except (ImageValidationError, UnidentifiedImageError, OSError, ValueError):
        return jsonify({"error": "Invalid image"}), 400

    prediction = {
        "capture_id": request.form.get("capture_id") or str(uuid4()),
        "label": result["label"],
        "confidence": result["confidence"],
        "predicted_at": datetime.now(timezone.utc).isoformat(),
    }

    try:
        save_prediction(prediction)
    except PyMongoError:
        return jsonify({"error": "Database unavailable"}), 503

    return jsonify(prediction), 200


if __name__ == "__main__":
    app.run(host="0.0.0.0", port=5001)
