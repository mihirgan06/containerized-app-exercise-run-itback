"""Image classification using a pretrained MobileNet model."""

from functools import lru_cache

import torch
from PIL import Image
from torchvision.models import (
    MobileNet_V3_Small_Weights,
    mobilenet_v3_small,
)


@lru_cache(maxsize=1)
def load_model():
    """Load and cache the pretrained model."""
    weights = MobileNet_V3_Small_Weights.DEFAULT
    model = mobilenet_v3_small(weights=weights)
    model.eval()

    return model, weights.transforms(), weights.meta["categories"]


def classify_image(image_file):
    """Classify an image and return its label and confidence."""
    model, preprocess, categories = load_model()

    with Image.open(image_file) as image:
        image = image.convert("RGB")
        tensor = preprocess(image).unsqueeze(0)

    with torch.inference_mode():
        output = model(tensor)
        probabilities = torch.softmax(output[0], dim=0)

    confidence, index = torch.max(probabilities, dim=0)

    return {
        "label": categories[index.item()],
        "confidence": round(confidence.item(), 4),
    }
