from io import BytesIO
from unittest.mock import Mock, patch

from PIL import Image
import torch

import classifier


def test_classify_image_uses_loaded_model():
    image = BytesIO()
    Image.new("RGB", (2, 2), "red").save(image, "PNG")
    image.seek(0)
    model = Mock(return_value=torch.tensor([[0.1, 0.9]]))
    model_data = (model, lambda item: torch.zeros(3, 2, 2), ["first", "second"])
    with patch.object(classifier, "load_model", return_value=model_data):
        result = classifier.classify_image(image)
    assert result["label"] == "second"
    assert 0 < result["confidence"] < 1
