"""Inference helper with input validation and edge-case handling for CIFAR-10."""

from pathlib import Path
from typing import Dict, Union

from PIL import Image, UnidentifiedImageError
import torch
from torchvision import transforms

from model import CIFAR10_CLASSES, CIFAR10CNN

CIFAR10_MEAN = (0.4914, 0.4822, 0.4465)
CIFAR10_STD = (0.2470, 0.2435, 0.2616)

INFER_TRANSFORM = transforms.Compose(
    [
        transforms.Resize((32, 32)),
        transforms.ToTensor(),
        transforms.Normalize(CIFAR10_MEAN, CIFAR10_STD),
    ]
)


def load_model(checkpoint_path: Union[str, Path], device: str = "cpu") -> CIFAR10CNN:
    """Load trained CIFAR10CNN weights from disk."""
    ckpt = Path(checkpoint_path)
    if not ckpt.is_file():
        raise FileNotFoundError(f"Model checkpoint not found: {ckpt}")
    model = CIFAR10CNN(num_classes=len(CIFAR10_CLASSES))
    state = torch.load(ckpt, map_location=device, weights_only=True)
    model.load_state_dict(state)
    model.to(device)
    model.eval()
    return model


def preprocess_input(source: Union[str, Path, Image.Image, torch.Tensor]) -> torch.Tensor:
    """Validate and convert an image path, PIL Image, or Tensor to (1, 3, 32, 32)."""
    if isinstance(source, (str, Path)):
        path = Path(source)
        if not path.is_file():
            raise FileNotFoundError(f"Image file not found: {path}")
        try:
            img = Image.open(path)
            img.load()
        except (UnidentifiedImageError, OSError) as exc:
            raise ValueError(f"Unreadable or corrupt image file: {path}") from exc
        # Handle grayscale (L) or RGBA images safely by converting to RGB
        if img.mode != "RGB":
            img = img.convert("RGB")
        return INFER_TRANSFORM(img).unsqueeze(0)

    if isinstance(source, Image.Image):
        img = source.convert("RGB") if source.mode != "RGB" else source
        return INFER_TRANSFORM(img).unsqueeze(0)

    if isinstance(source, torch.Tensor):
        tensor = source.float()
        if tensor.ndim == 3:
            tensor = tensor.unsqueeze(0)
        if tensor.ndim != 4 or tensor.shape[1] != 3:
            raise ValueError(
                f"Expected tensor of shape (3, H, W) or (N, 3, H, W), got {tuple(source.shape)}."
            )
        if not torch.isfinite(tensor).all():
            raise ValueError("Input tensor contains NaN or Inf values.")
        return tensor

    raise TypeError(
        f"Unsupported input type {type(source).__name__}; expected Path, str, PIL.Image, or torch.Tensor."
    )


@torch.no_grad()
def predict_image(
    model: CIFAR10CNN,
    source: Union[str, Path, Image.Image, torch.Tensor],
    device: str = "cpu",
) -> Dict[str, Union[str, float, Dict[str, float]]]:
    """Run inference on a single image and return predicted label and confidence."""
    batch = preprocess_input(source).to(device)
    logits = model(batch)
    probs = torch.softmax(logits, dim=1).squeeze(0)
    conf, idx = torch.max(probs, dim=0)
    return {
        "label": CIFAR10_CLASSES[int(idx.item())],
        "confidence": float(conf.item()),
        "probabilities": {
            cls_name: float(probs[i].item())
            for i, cls_name in enumerate(CIFAR10_CLASSES)
        },
    }
