"""Shared reproducibility and image helpers."""
from __future__ import annotations
import random
from pathlib import Path
from typing import Any
import numpy as np

def seed_everything(seed: int) -> None:
    random.seed(seed); np.random.seed(seed)
    try:
        import torch
        torch.manual_seed(seed)
        if torch.cuda.is_available(): torch.cuda.manual_seed_all(seed)
    except ImportError: pass

def ensure(path: str | Path) -> Path:
    p = Path(path); p.mkdir(parents=True, exist_ok=True); return p

def load_config(path: str | Path = "configs/default.yaml", quick: bool = False) -> dict[str, Any]:
    import yaml
    cfg = yaml.safe_load(Path(path).read_text())
    if quick:
        cfg.update(cfg.pop("quick"))
    else: cfg.pop("quick", None)
    return cfg
