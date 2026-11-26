from dataclasses import dataclass
from typing import BinaryIO

import cv2
import numpy as np
from PIL import Image, ImageOps, UnidentifiedImageError

MIN_WIDTH = 224
MIN_HEIGHT = 224
BLUR_THRESHOLD = 100.0
LOCAL_STRUCTURE_THRESHOLD = 0.3
STRUCTURE_SIZE = 128


@dataclass(frozen=True)
class PhotoQuality:
    acceptable: bool
    message: str


def check_photo_quality(image_file: BinaryIO) -> PhotoQuality:
    try:
        with Image.open(image_file) as image:
            rgb = ImageOps.exif_transpose(image).convert("RGB")
    except (UnidentifiedImageError, OSError, Image.DecompressionBombError) as error:
        raise ValueError("Upload a valid image file.") from error

    width, height = rgb.size
    if width < MIN_WIDTH or height < MIN_HEIGHT:
        return PhotoQuality(False, f"Use an image at least {MIN_WIDTH} x {MIN_HEIGHT} pixels.")

    gray = cv2.cvtColor(np.asarray(rgb), cv2.COLOR_RGB2GRAY)
    blur_score = float(cv2.Laplacian(gray, cv2.CV_64F).var())
    if blur_score < BLUR_THRESHOLD:
        return PhotoQuality(False, "The photo is too blurry. Hold the phone steady and refocus on one panel.")
    structure = cv2.resize(gray, (STRUCTURE_SIZE, STRUCTURE_SIZE), interpolation=cv2.INTER_AREA)
    structure_variance = float(structure.var())
    if structure_variance == 0:
        structure_score = 0.0
    else:
        smooth = cv2.GaussianBlur(structure, (0, 0), 1.0)
        structure_score = float(smooth.var() / structure_variance)
    if structure_score < LOCAL_STRUCTURE_THRESHOLD:
        return PhotoQuality(
            False,
            "We could not identify a solar panel in this image; it looks like unstructured noise. "
            "Upload a clear photo of one panel.",
        )
    return PhotoQuality(True, "Photo size and sharpness checks passed.")
