"""Validation helpers for uploaded image files."""

from pathlib import Path

from PIL import Image, UnidentifiedImageError

MAX_IMAGE_BYTES = 10 * 1024 * 1024
ALLOWED_IMAGE_FORMATS = {"JPEG", "PNG", "GIF", "WEBP"}
FORMAT_TO_MIMETYPE = {
    "JPEG": "image/jpeg",
    "PNG": "image/png",
    "GIF": "image/gif",
    "WEBP": "image/webp",
}


class ImageValidationError(ValueError):
    """Raised when an uploaded file is not an acceptable image."""


def validate_image(image_file, max_bytes=MAX_IMAGE_BYTES):
    """Validate an uploaded image and reset its stream for later processing.

    The file is checked by its actual image data rather than its filename.  When
    a MIME type is supplied by the client, it must agree with that data.
    """
    stream = image_file.stream

    try:
        stream.seek(0, 2)
        size = stream.tell()
        stream.seek(0)
    except (AttributeError, OSError):
        raise ImageValidationError("Unable to read image") from None

    if size > max_bytes:
        raise ImageValidationError("Image exceeds the 10 MB size limit")

    try:
        with Image.open(stream) as image:
            image_format = image.format
            image.verify()
    except (UnidentifiedImageError, OSError, ValueError):
        raise ImageValidationError("Invalid image") from None
    finally:
        stream.seek(0)

    if image_format not in ALLOWED_IMAGE_FORMATS:
        raise ImageValidationError("Unsupported image type")

    mimetype = image_file.mimetype
    expected_mimetype = FORMAT_TO_MIMETYPE[image_format]
    if mimetype and mimetype != expected_mimetype:
        raise ImageValidationError("Image type does not match its contents")

    suffix = Path(image_file.filename or "").suffix.lower()
    if suffix and suffix not in {".jpg", ".jpeg", ".png", ".gif", ".webp"}:
        raise ImageValidationError("Unsupported image type")

