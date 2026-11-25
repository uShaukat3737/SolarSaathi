from dataclasses import dataclass
from io import BytesIO
from pathlib import Path
from typing import BinaryIO

import cv2
import numpy as np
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
    gradcam_png: bytes | None = None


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

    def gradcam(self, image_file: Path | BinaryIO) -> bytes:
        try:
            with Image.open(image_file) as image:
                rgb = ImageOps.exif_transpose(image).convert("RGB")
        except (UnidentifiedImageError, OSError, Image.DecompressionBombError) as error:
            raise ValueError("Upload a valid image file.") from error

        image_tensor = IMAGE_TO_TENSOR(rgb)
        activations = []
        gradients = []

        def save_activation(_, __, output):
            activations.append(output)

        def save_gradient(_, __, output):
            gradients.append(output[0])

        last_conv = next(
            module for module in reversed(list(self.model.modules()))
            if isinstance(module, torch.nn.Conv2d)
        )
        handle_activation = last_conv.register_forward_hook(save_activation)
        handle_gradient = last_conv.register_full_backward_hook(save_gradient)
        try:
            self.model.zero_grad(set_to_none=True)
            logits = self.model(image_tensor.unsqueeze(0))
            score = logits[0, logits.argmax(dim=1)]
            score.backward()
        finally:
            handle_activation.remove()
            handle_gradient.remove()

        weights = gradients[0][0].mean(dim=(1, 2), keepdim=True)
        cam = (weights * activations[0][0]).sum(dim=0).detach().cpu().numpy()
        cam = np.maximum(cam, 0)
        cam /= float(cam.max()) if float(cam.max()) > 0 else 1.0
        cam = cv2.resize(cam, (rgb.width, rgb.height), interpolation=cv2.INTER_CUBIC)
        values = np.clip(cam, 0, 1)
        red = np.clip(1.5 - np.abs(4 * values - 3), 0, 1)
        green = np.clip(1.5 - np.abs(4 * values - 2), 0, 1)
        blue = np.clip(1.5 - np.abs(4 * values - 1), 0, 1)
        heatmap = np.uint8(np.stack((red, green, blue), axis=-1) * 255)
        base = np.asarray(rgb).copy()
        overlay = np.uint8(0.55 * base + 0.45 * heatmap)
        output = BytesIO()
        Image.fromarray(overlay).save(output, format="PNG")
        return output.getvalue()


def load_classifier(checkpoint: Path, *, model_name: str = "resnet18") -> Classifier:
    model = build_model(model_name, num_classes=len(LABELS), pretrained=False)
    model.load_state_dict(torch.load(checkpoint, map_location="cpu", weights_only=True))
    return Classifier(model)
