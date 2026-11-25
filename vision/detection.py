"""Optional YOLO panel/defect inference for the web report."""
from dataclasses import dataclass
from pathlib import Path
from typing import BinaryIO, Callable

from PIL import Image, ImageOps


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
        return DetectionSummary(panel, defects, affected)


def _tolist(value):
    if hasattr(value, "detach"):
        value = value.detach().cpu()
    if hasattr(value, "tolist"):
        value = value.tolist()
    return value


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
