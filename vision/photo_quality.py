from dataclasses import dataclass
from typing import BinaryIO

import cv2
import numpy as np
from PIL import Image, ImageOps, UnidentifiedImageError

MIN_WIDTH = 224
MIN_HEIGHT = 224
BLUR_THRESHOLD = 100.0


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
    return PhotoQuality(True, "Photo size and sharpness checks passed.")
