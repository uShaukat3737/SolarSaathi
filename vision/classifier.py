from dataclasses import dataclass
from pathlib import Path
from typing import BinaryIO

from PIL import Image, ImageOps, UnidentifiedImageError
import torch
from torchvision import transforms
from vision.dataset_prep import LABELS as DATASET_LABELS
from vision.models import build_model

LABELS = tuple(sorted(DATASET_LABELS.values()))
IMAGE_SIZE = 224
IMAGENET_MEAN = (0.485, 0.456, 0.406)
IMAGENET_STD = (0.229, 0.224, 0.225)
IMAGE_TO_TENSOR = transforms.Compose([
    transforms.Resize((IMAGE_SIZE, IMAGE_SIZE)),
    transforms.ToTensor(),
    transforms.Normalize(IMAGENET_MEAN, IMAGENET_STD),
])


@dataclass(frozen=True)
class Prediction:
    label: str
    confidence: float


class Classifier:
    def __init__(self, model: torch.nn.Module):
        self.model = model.eval()

    def predict(self, image_file: Path | BinaryIO) -> Prediction:
        try:
            with Image.open(image_file) as image:
                image_tensor = IMAGE_TO_TENSOR(ImageOps.exif_transpose(image).convert("RGB"))
        except (UnidentifiedImageError, OSError, Image.DecompressionBombError) as error:
            raise ValueError("Upload a valid image file.") from error

        with torch.inference_mode():
            probabilities = self.model(image_tensor.unsqueeze(0)).softmax(dim=1)
            confidence, index = probabilities[0].max(dim=0)
        return Prediction(LABELS[index.item()], confidence.item())


def load_classifier(checkpoint: Path, *, model_name: str = "resnet18") -> Classifier:
    model = build_model(model_name, num_classes=len(LABELS), pretrained=False)
    model.load_state_dict(torch.load(checkpoint, map_location="cpu", weights_only=True))
    return Classifier(model)
