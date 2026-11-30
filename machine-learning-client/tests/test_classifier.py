"""Tests for image classification without downloading model weights."""

import io
from unittest.mock import MagicMock

import torch
from PIL import Image

import classifier


def test_load_model_caches_model_and_metadata(monkeypatch):
    model = MagicMock()
    weights = MagicMock()
    weights.meta = {"categories": ["cat", "dog"]}
    weights.transforms.return_value = "preprocess"

    monkeypatch.setattr(
        classifier,
        "MobileNet_V3_Small_Weights",
        MagicMock(DEFAULT=weights),
    )
    factory = MagicMock(return_value=model)
    monkeypatch.setattr(classifier, "mobilenet_v3_small", factory)
    classifier.load_model.cache_clear()

    try:
        result = classifier.load_model()

        assert result == (model, "preprocess", ["cat", "dog"])
        model.eval.assert_called_once_with()
        factory.assert_called_once_with(weights=weights)
        assert classifier.load_model() is result
        factory.assert_called_once()
    finally:
        classifier.load_model.cache_clear()


def test_classify_image_returns_top_label_and_confidence(monkeypatch):
    model = MagicMock(return_value=torch.tensor([[1.0, 3.0]]))
    preprocess = MagicMock(return_value=torch.zeros(3, 2, 2))
    monkeypatch.setattr(
        classifier,
        "load_model",
        lambda: (model, preprocess, ["cat", "dog"]),
    )

    image_file = io.BytesIO()
    Image.new("RGB", (2, 2)).save(image_file, format="PNG")
    image_file.seek(0)

    result = classifier.classify_image(image_file)

    assert result["label"] == "dog"
    assert result["confidence"] == 0.8808
    preprocess.assert_called_once()
    assert model.call_args.args[0].shape == (1, 3, 2, 2)
