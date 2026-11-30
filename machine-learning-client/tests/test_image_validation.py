"""Tests for image upload validation."""

from io import BytesIO
import unittest

from PIL import Image
from werkzeug.datastructures import FileStorage

from image_validation import ImageValidationError, validate_image


def image_upload(image_format="PNG", mimetype="image/png", filename="photo.png"):
    contents = BytesIO()
    Image.new("RGB", (2, 2), "white").save(contents, image_format)
    contents.seek(0)
    return FileStorage(contents, filename=filename, content_type=mimetype)


class ValidateImageTests(unittest.TestCase):
    def test_accepts_supported_image_and_resets_stream(self):
        upload = image_upload()

        validate_image(upload)

        self.assertEqual(upload.stream.read(8), b"\x89PNG\r\n\x1a\n")

    def test_rejects_non_image_content(self):
        upload = FileStorage(BytesIO(b"not an image"), filename="photo.png")

        with self.assertRaisesRegex(ImageValidationError, "Invalid image"):
            validate_image(upload)

    def test_rejects_mime_type_that_disagrees_with_content(self):
        upload = image_upload(mimetype="image/jpeg")

        with self.assertRaisesRegex(ImageValidationError, "does not match"):
            validate_image(upload)

    def test_rejects_oversized_upload(self):
        upload = FileStorage(BytesIO(b"x" * 11), filename="photo.png")

        with self.assertRaisesRegex(ImageValidationError, "size limit"):
            validate_image(upload, max_bytes=10)


if __name__ == "__main__":
    unittest.main()
