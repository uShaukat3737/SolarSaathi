import argparse
import json
from pathlib import Path

import torch
from torch import nn
from torch.utils.data import DataLoader
from torchvision import datasets, transforms
from vision.classifier import IMAGE_SIZE, IMAGE_TO_TENSOR, LABELS, load_classifier
from vision.models import MODEL_NAMES, build_model as build_classifier_model, fine_tune_modules
from vision.training_state import atomic_save, restore_epoch, save_epoch

SEED = 42
BATCH_SIZE = 24
LEARNING_RATE = 0.0004
TRAINING_THREADS = 4


def build_model(model_name: str, *, pretrained: bool) -> nn.Module:
    """Build a supported classifier with the SolarSaathi output size."""
    return build_classifier_model(model_name, num_classes=len(LABELS), pretrained=pretrained)


def configure_fine_tuning(model_name: str, model: nn.Module) -> tuple[nn.Module, ...]:
    """Freeze the shared backbone policy except final stage(s) and classifier."""
    model.requires_grad_(False)
    modules = fine_tune_modules(model_name, model)
    for module in modules:
        module.requires_grad_(True)
    return modules


def resolve_device(name: str) -> torch.device:
    if name == "cuda" and not torch.cuda.is_available():
        raise ValueError("Select a GPU runtime in Colab before starting training.")
    return torch.device(name)


@torch.inference_mode()
def evaluate(model, batches, *, device: torch.device = torch.device("cpu")) -> dict:
    model.eval()
    class_count = len(LABELS)
    matrix = torch.zeros((class_count, class_count), dtype=torch.int64)
    for images, truth in batches:
        predictions = model(images.to(device)).argmax(dim=1).cpu()
        matrix += torch.bincount(truth * class_count + predictions, minlength=class_count**2).reshape_as(matrix)
    result = {}
    for index, label in enumerate(LABELS):
        correct = matrix[index, index].item()
        support = matrix[index].sum().item()
        predicted = matrix[:, index].sum().item()
        result[label] = {
            "precision": correct / max(predicted, 1),
            "recall": correct / max(support, 1),
            "f1": 2 * correct / max(support + predicted, 1),
            "support": support,
        }
    return {
        "macro_f1": sum(metrics["f1"] for metrics in result.values()) / class_count,
        "per_class": result,
        "confusion_matrix": matrix.tolist(),
    }


def training_transform(robust: bool) -> transforms.Compose:
    augmentation = [transforms.Resize((IMAGE_SIZE, IMAGE_SIZE)), transforms.RandomHorizontalFlip()]
    if robust:
        augmentation.extend([
            transforms.RandomPerspective(distortion_scale=0.2, p=0.3),
            transforms.ColorJitter(brightness=0.25, contrast=0.25),
            transforms.RandomApply([transforms.GaussianBlur(kernel_size=3)], p=0.2),
        ])
    return transforms.Compose([*augmentation, IMAGE_TO_TENSOR])


def load_split(path: Path, transform) -> datasets.ImageFolder:
    dataset = datasets.ImageFolder(path, transform=transform)
    if tuple(dataset.classes) != LABELS:
        raise ValueError(f"{path.name} must contain all four classifier labels.")
    return dataset


def fit_classifier(
    data: Path,
    checkpoint: Path,
    *,
    epochs: int,
    robust: bool,
    device: torch.device,
    resume: bool = False,
    model_name: str = "resnet18",
) -> list[dict]:
    if epochs < 1:
        raise ValueError("Choose at least one training epoch.")
    torch.manual_seed(SEED)
    torch.set_num_threads(TRAINING_THREADS)
    training = load_split(data / "train", training_transform(robust))
    validation = load_split(data / "val", IMAGE_TO_TENSOR)
    training_batches = DataLoader(training, batch_size=BATCH_SIZE, shuffle=True)
    validation_batches = DataLoader(validation, batch_size=BATCH_SIZE)
    counts = torch.bincount(torch.tensor(training.targets), minlength=len(LABELS))
    criterion = nn.CrossEntropyLoss(weight=(1 / counts.float().sqrt()).to(device))

    model = build_model(model_name, pretrained=not resume)
    trainable_modules = configure_fine_tuning(model_name, model)
    model.to(device)
    optimizer = torch.optim.AdamW(filter(lambda parameter: parameter.requires_grad, model.parameters()), lr=LEARNING_RATE)
    checkpoint.parent.mkdir(parents=True, exist_ok=True)
    if resume:
        state = restore_epoch(checkpoint, model, optimizer, robust=robust)
        history = state["history"]
        best_model = state["best_model"]
        print(f"Resuming after epoch {len(history)}", flush=True)
    else:
        history, best_model = [], {}
    best_f1 = max((metrics["macro_f1"] for metrics in history), default=-1.0)
    for epoch in range(len(history), epochs):
        model.eval()
        for module in trainable_modules:
            module.train()
        for images, truth in training_batches:
            optimizer.zero_grad()
            criterion(model(images.to(device)), truth.to(device)).backward()
            optimizer.step()
        metrics = evaluate(model, validation_batches, device=device)
        history.append(metrics)
        score = metrics["macro_f1"]
        print(f"Epoch {epoch + 1}/{epochs}: validation macro F1 {score:.4f}", flush=True)
        improved = score > best_f1
        if improved:
            best_model = {name: tensor.detach().cpu().clone() for name, tensor in model.state_dict().items()}
            best_f1 = score
        save_epoch(checkpoint, model, optimizer, history, best_model, robust=robust)
        if improved:
            atomic_save(best_model, checkpoint)
    return history


def main() -> None:
    parser = argparse.ArgumentParser(description="Fine-tune a SolarSaathi classifier.")
    parser.add_argument("dataset", type=Path)
    parser.add_argument("checkpoint", type=Path)
    parser.add_argument("metrics", type=Path)
    parser.add_argument("--epochs", type=int, default=5)
    parser.add_argument("--device", choices=("cpu", "cuda"), default="cuda")
    parser.add_argument("--robust", action="store_true")
    parser.add_argument("--test", action="store_true", help="Evaluate the selected checkpoint on the held-out split.")
    parser.add_argument("--resume", action="store_true", help="Restore the latest completed epoch and optimizer.")
    parser.add_argument("--model", choices=MODEL_NAMES, default="resnet18")
    args = parser.parse_args()
    try:
        device = resolve_device(args.device)
    except ValueError as error:
        parser.error(str(error))
    validation = fit_classifier(
        args.dataset,
        args.checkpoint,
        epochs=args.epochs,
        robust=args.robust,
        device=device,
        resume=args.resume,
        model_name=args.model,
    )
    metrics = {"labels": LABELS, "robust_augmentation": args.robust, "validation": validation}
    if args.test:
        model = load_classifier(args.checkpoint, model_name=args.model).model.to(device)
        test = load_split(args.dataset / "test", IMAGE_TO_TENSOR)
        metrics["test"] = evaluate(model, DataLoader(test, batch_size=BATCH_SIZE), device=device)
    args.metrics.parent.mkdir(parents=True, exist_ok=True)
    args.metrics.write_text(json.dumps(metrics, indent=2) + "\n", encoding="utf-8")


if __name__ == "__main__":
    main()
