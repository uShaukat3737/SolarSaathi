from torch import nn
from torchvision.models import (
    EfficientNet_V2_S_Weights,
    MobileNet_V2_Weights,
    ResNet18_Weights,
    efficientnet_v2_s,
    mobilenet_v2,
    resnet18,
)


MODEL_NAMES = ("resnet18", "efficientnet_v2_s", "mobilenet_v2")


def build_model(model_name: str, *, num_classes: int, pretrained: bool) -> nn.Module:
    if model_name == "resnet18":
        model = resnet18(weights=ResNet18_Weights.DEFAULT if pretrained else None)
        model.fc = nn.Linear(model.fc.in_features, num_classes)
        return model
    if model_name == "efficientnet_v2_s":
        model = efficientnet_v2_s(weights=EfficientNet_V2_S_Weights.DEFAULT if pretrained else None)
        model.classifier[1] = nn.Linear(model.classifier[1].in_features, num_classes)
        return model
    if model_name == "mobilenet_v2":
        model = mobilenet_v2(weights=MobileNet_V2_Weights.DEFAULT if pretrained else None)
        model.classifier[1] = nn.Linear(model.classifier[1].in_features, num_classes)
        return model
    raise ValueError(f"Unknown model: {model_name}. Choose one of {', '.join(MODEL_NAMES)}.")
