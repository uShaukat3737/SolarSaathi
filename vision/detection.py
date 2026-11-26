"""Optional YOLO panel/defect inference for the web report."""
from dataclasses import dataclass
from io import BytesIO
import math
from pathlib import Path
from typing import BinaryIO, Callable

from PIL import Image, ImageDraw, ImageFont, ImageOps

MAX_OVERLAY_EDGE = 1280
PANEL_COLOR = (0, 120, 70)
DEFECT_COLOR = (190, 35, 35)
DEFECT_LABELS = {
    "bird_drop": "bird droppings",
    "cracked": "cracking",
    "dusty": "dust/dirt",
}


@dataclass(frozen=True)
class DetectionBox:
    class_name: str
    confidence: float
    x1: float
    y1: float
    x2: float
    y2: float

    @property
    def area(self) -> float:
        return max(0.0, self.x2 - self.x1) * max(0.0, self.y2 - self.y1)


@dataclass(frozen=True)
class DetectionSummary:
    panel: DetectionBox | None
    defects: tuple[DetectionBox, ...]
    affected_area_pct: float | None
    overlay_jpeg: bytes | None = None


class Detector:
    def __init__(self, model):
        self.model = model

    def detect(self, image_file: Path | BinaryIO) -> DetectionSummary:
        try:
            with Image.open(image_file) as image:
                image = ImageOps.exif_transpose(image).convert("RGB")
                results = self.model(image)
        except (OSError, ValueError) as error:
            raise ValueError("Upload a valid image file.") from error
        if not results:
            return DetectionSummary(None, (), None)
        result = results[0]
        boxes = getattr(result, "boxes", None)
        if boxes is None:
            return DetectionSummary(None, (), None)
        names = getattr(result, "names", None) or getattr(self.model, "names", {})
        xyxy = _tolist(getattr(boxes, "xyxy", []))
        confidence = _tolist(getattr(boxes, "conf", []))
        classes = _tolist(getattr(boxes, "cls", []))
        detections = []
        for coordinates, score, class_index in zip(xyxy, confidence, classes):
            if len(coordinates) != 4:
                continue
            name = names.get(int(class_index), str(int(class_index))) if isinstance(names, dict) else names[int(class_index)]
            detections.append(DetectionBox(str(name), float(score), *(float(value) for value in coordinates)))
        panels = [item for item in detections if item.class_name == "panel"]
        panel = max(panels, key=lambda item: item.confidence, default=None)
        defects = tuple(item for item in detections if item.class_name != "panel")
        affected = None
        if panel is not None and panel.area > 0 and defects:
            affected = min(100.0, sum(item.area for item in defects) / panel.area * 100.0)
        overlay = _annotated_preview(image, detections)
        return DetectionSummary(panel, defects, affected, overlay)


def _tolist(value):
    if hasattr(value, "detach"):
        value = value.detach().cpu()
    if hasattr(value, "tolist"):
        value = value.tolist()
    return value


def _annotated_preview(image: Image.Image, detections: list[DetectionBox]) -> bytes | None:
    if not detections:
        return None

    original_width, original_height = image.size
    preview = image.copy()
    preview.thumbnail((MAX_OVERLAY_EDGE, MAX_OVERLAY_EDGE), Image.Resampling.LANCZOS)
    scale_x = preview.width / original_width
    scale_y = preview.height / original_height
    line_width = max(2, round(min(preview.size) / 300))
    font = ImageFont.load_default(size=14)
    draw = ImageDraw.Draw(preview)

    for detection in detections:
        if not all(math.isfinite(value) for value in (detection.x1, detection.y1, detection.x2, detection.y2)):
            continue
        x1 = max(0, min(preview.width - 1, round(detection.x1 * scale_x)))
        y1 = max(0, min(preview.height - 1, round(detection.y1 * scale_y)))
        x2 = max(0, min(preview.width - 1, round(detection.x2 * scale_x)))
        y2 = max(0, min(preview.height - 1, round(detection.y2 * scale_y)))
        if x2 <= x1 or y2 <= y1:
            continue

        is_panel = detection.class_name == "panel"
        color = PANEL_COLOR if is_panel else DEFECT_COLOR
        if is_panel:
            label = "Panel"
        else:
            defect_label = DEFECT_LABELS.get(detection.class_name, detection.class_name.replace("_", " "))
            label = f"Possible {defect_label}"
        draw.rectangle((x1, y1, x2, y2), outline=color, width=line_width)
        text_bounds = draw.textbbox((0, 0), label, font=font)
        label_height = text_bounds[3] - text_bounds[1]
        label_width = text_bounds[2] - text_bounds[0]
        label_left = max(0, min(x1, preview.width - label_width - 8))
        label_top = max(0, y1 - label_height - 6)
        draw.rectangle(
            (label_left, label_top, label_left + label_width + 8, label_top + label_height + 6),
            fill=color,
        )
        draw.text((label_left + 4, label_top + 3), label, fill=(255, 255, 255), font=font)

    output = BytesIO()
    preview.save(output, format="JPEG", quality=82, optimize=True)
    return output.getvalue()


def load_detector(checkpoint: Path, *, model_factory: Callable[[Path], object] | None = None) -> Detector:
    if not checkpoint.is_file():
        raise FileNotFoundError(f"Detector checkpoint not found: {checkpoint}")
    if model_factory is None:
        try:
            from ultralytics import YOLO
        except ImportError as error:
            raise RuntimeError("Install ultralytics to enable panel detection.") from error
        model_factory = YOLO
    return Detector(model_factory(checkpoint))
