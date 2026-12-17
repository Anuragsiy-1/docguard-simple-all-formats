"""Training, calibration, and conservative inference routines."""
from __future__ import annotations
from pathlib import Path
import cv2
import numpy as np
import torch
from torch.utils.data import DataLoader, Dataset
from .model import DualStreamNet

class Pages(Dataset):
    def __init__(self, root: str | Path, split: str, size: int) -> None:
        self.images = sorted((Path(root) / split / "images").glob("*.png")); self.size = size; self.augment = split == "train"
    def __len__(self) -> int: return len(self.images)
    def __getitem__(self, index: int) -> tuple[torch.Tensor, torch.Tensor]:
        path = self.images[index]; image = cv2.cvtColor(cv2.imread(str(path)), cv2.COLOR_BGR2RGB)
        mask = cv2.imread(str(path).replace("images", "masks"), cv2.IMREAD_GRAYSCALE)
        if self.augment and np.random.random() < .45:
            # Simulate ordinary screenshots/scans so the detector does not
            # confuse JPEG artifacts or mild blur with a local edit.
            quality = int(np.random.randint(45, 86))
            encoded = cv2.imencode(".jpg", cv2.cvtColor(image, cv2.COLOR_RGB2BGR), [cv2.IMWRITE_JPEG_QUALITY, quality])[1]
            image = cv2.cvtColor(cv2.imdecode(encoded, cv2.IMREAD_COLOR), cv2.COLOR_BGR2RGB)
            scale = float(np.random.uniform(.55, .9)); reduced = cv2.resize(image, None, fx=scale, fy=scale, interpolation=cv2.INTER_AREA)
            image = cv2.resize(reduced, (image.shape[1], image.shape[0]), interpolation=cv2.INTER_CUBIC)
            if np.random.random() < .5: image = cv2.GaussianBlur(image, (3, 3), 0)
        image = cv2.resize(image, (self.size, self.size)); mask = cv2.resize(mask, (self.size, self.size), interpolation=cv2.INTER_NEAREST)
        return torch.from_numpy(image.transpose(2, 0, 1)).float() / 255, torch.from_numpy(mask[None]).float() / 255

def _loss(output: torch.Tensor, target: torch.Tensor) -> torch.Tensor:
    bce = torch.nn.functional.binary_cross_entropy_with_logits(output, target); probability = torch.sigmoid(output)
    dice = 1 - (2 * (probability * target).sum() + 1) / ((probability + target).sum() + 1)
    return bce + dice

def _validation_predictions(model: DualStreamNet, loader: DataLoader, device: str) -> tuple[np.ndarray, np.ndarray]:
    probabilities: list[np.ndarray] = []; targets: list[np.ndarray] = []; model.eval()
    with torch.no_grad():
        for image, mask in loader:
            probabilities.append(torch.sigmoid(model(image.to(device))).cpu().numpy()[:, 0]); targets.append(mask.numpy()[:, 0])
    return np.concatenate(probabilities), np.concatenate(targets)

def _best_threshold(probabilities: np.ndarray, targets: np.ndarray) -> tuple[float, float]:
    """Measure the best pixel threshold using held-out validation pages."""
    best_threshold, best_f1 = .75, -1.0
    for threshold in np.linspace(.15, .95, 33):
        predicted, actual = probabilities >= threshold, targets >= .5
        tp = np.logical_and(predicted, actual).sum(); fp = np.logical_and(predicted, ~actual).sum(); fn = np.logical_and(~predicted, actual).sum()
        f1 = (2 * tp) / (2 * tp + fp + fn + 1e-9)
        if f1 > best_f1: best_threshold, best_f1 = float(threshold), float(f1)
    return best_threshold, best_f1

def train_model(data: str = "data", model_path: str = "models/best.pt", size: int = 256, epochs: int = 6, batch_size: int = 4, lr: float = .001, frequency: bool = True) -> list[float]:
    """Train a model and save its validation-tuned threshold in the checkpoint."""
    device = "cuda" if torch.cuda.is_available() else "cpu"; model = DualStreamNet(frequency=frequency).to(device)
    optimizer = torch.optim.AdamW(model.parameters(), lr=lr); scheduler = torch.optim.lr_scheduler.ReduceLROnPlateau(optimizer, patience=2)
    train_loader = DataLoader(Pages(data, "train", size), batch_size=batch_size, shuffle=True); validation_loader = DataLoader(Pages(data, "val", size), batch_size=batch_size)
    best_f1 = -1.0; history: list[float] = []
    for _ in range(epochs):
        model.train(); losses: list[float] = []
        for image, mask in train_loader:
            optimizer.zero_grad(); loss = _loss(model(image.to(device)), mask.to(device)); loss.backward(); optimizer.step(); losses.append(float(loss.item()))
        mean_loss = float(np.mean(losses)); scheduler.step(mean_loss); history.append(mean_loss)
        probabilities, targets = _validation_predictions(model, validation_loader, device); threshold, validation_f1 = _best_threshold(probabilities, targets)
        if validation_f1 >= best_f1:
            best_f1 = validation_f1; Path(model_path).parent.mkdir(parents=True, exist_ok=True)
            torch.save({"state": model.state_dict(), "size": size, "frequency": frequency, "threshold": threshold, "validation_pixel_f1": validation_f1}, model_path)
    return history

def _meaningful_regions(probability: np.ndarray, threshold: float) -> tuple[np.ndarray, list[dict[str, object]]]:
    """Keep compact local components; reject whole-page uncertain predictions."""
    raw = (probability >= threshold).astype(np.uint8); cleaned = cv2.morphologyEx(raw, cv2.MORPH_OPEN, np.ones((3, 3), np.uint8))
    count, labels, stats, _ = cv2.connectedComponentsWithStats(cleaned); height, width = probability.shape; page_area = height * width
    accepted = np.zeros_like(raw); regions: list[dict[str, object]] = []
    for index in range(1, count):
        x, y, w, h, area = [int(value) for value in stats[index]]; touches = int(x <= 1) + int(y <= 1) + int(x + w >= width - 1) + int(y + h >= height - 1)
        # Ignore isolated scan/JPEG specks. A review region must have enough
        # spatial extent to be meaningful to a human reviewer.
        if area < 120 or area > page_area * .28 or touches >= 3: continue
        accepted[labels == index] = 1; regions.append({"bbox": [x, y, w, h], "confidence": float(probability[labels == index].mean()), "source": "neural"})
    return accepted, regions

def detect_image(image: str | Path, model_path: str = "models/best.pt", threshold: float | None = None):
    """Return calibrated probability map, mask and conservative review regions."""
    checkpoint = torch.load(model_path, map_location="cpu", weights_only=False); model = DualStreamNet(frequency=checkpoint.get("frequency", True)); model.load_state_dict(checkpoint["state"]); model.eval()
    size = checkpoint["size"]; original = cv2.imread(str(image))
    if original is None: raise ValueError("Unable to read image for tamper analysis.")
    height, width = original.shape[:2]; rgb = cv2.cvtColor(original, cv2.COLOR_BGR2RGB); tensor = torch.from_numpy(cv2.resize(rgb, (size, size)).transpose(2, 0, 1)).float()[None] / 255
    with torch.no_grad(): probability = torch.sigmoid(model(tensor))[0, 0].numpy()
    probability = cv2.resize(probability, (width, height)); chosen_threshold = float(checkpoint.get("threshold", .75) if threshold is None else threshold)
    mask, regions = _meaningful_regions(probability, chosen_threshold)
    return probability, mask, regions
