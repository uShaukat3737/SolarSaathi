import os
from pathlib import Path
from tempfile import NamedTemporaryFile

import torch


def atomic_save(value: dict, path: Path) -> None:
    with NamedTemporaryFile(dir=path.parent, delete=False) as stream:
        temporary = Path(stream.name)
        try:
            torch.save(value, stream)
            stream.flush()
            os.fsync(stream.fileno())
            stream.close()
            temporary.replace(path)
        finally:
            temporary.unlink(missing_ok=True)


def save_epoch(checkpoint: Path, model, optimizer, history: list[dict], best_model: dict, *, robust: bool) -> None:
    device = next(model.parameters()).device
    state = {
        "model": model.state_dict(),
        "optimizer": optimizer.state_dict(),
        "history": history,
        "best_model": best_model,
        "robust": robust,
        "cpu_rng": torch.get_rng_state(),
        "cuda_rng": torch.cuda.get_rng_state(device) if device.type == "cuda" else None,
    }
    atomic_save(state, checkpoint.with_suffix(".state.pt"))


def restore_epoch(checkpoint: Path, model, optimizer, *, robust: bool) -> dict:
    state = torch.load(checkpoint.with_suffix(".state.pt"), map_location="cpu", weights_only=True)
    if state["robust"] != robust:
        raise ValueError("Resume with the same augmentation settings as the saved run.")
    model.load_state_dict(state["model"])
    optimizer.load_state_dict(state["optimizer"])
    device = next(model.parameters()).device
    if state["cuda_rng"] is not None and device.type == "cuda":
        torch.cuda.set_rng_state(state["cuda_rng"], device)
    torch.set_rng_state(state["cpu_rng"])
    atomic_save(state["best_model"], checkpoint)
    return state
