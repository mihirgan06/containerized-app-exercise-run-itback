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
    loaded_model = (model, lambda image: torch.zeros(3, 2, 2), ["first", "second"])
    with patch.object(classifier, "load_model", return_value=loaded_model):
        result = classifier.classify_image(image)
    assert result["label"] == "second"
    assert 0 < result["confidence"] < 1


def test_load_model_caches_pretrained_model():
    """Verify that the pretrained model is loaded only once."""
    classifier.load_model.cache_clear()
    try:
        with patch.object(classifier, "mobilenet_v3_small") as factory:
            first = classifier.load_model()
            second = classifier.load_model()

            assert first is second
            factory.assert_called_once_with(
                weights=classifier.MobileNet_V3_Small_Weights.DEFAULT
            )
            factory.return_value.eval.assert_called_once()
    finally:
        classifier.load_model.cache_clear()
