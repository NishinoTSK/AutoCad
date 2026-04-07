"""Shared utilities for the floor-plan-to-3D pipeline."""

from __future__ import annotations

from pathlib import Path
from typing import Any

import yaml


def load_config(config_path: str | Path | None = None) -> dict[str, Any]:
    """Load and return the YAML configuration, falling back to defaults."""
    defaults: dict[str, Any] = {
        "wall_height": 2.8,
        "door_height": 2.1,
        "window_height": 1.2,
        "window_sill_height": 0.9,
        "wall_thickness": 0.15,
        "floor_thickness": 0.05,
        "ceiling": True,
        "scale_factor": 1.0,
        "layer_mapping": {
            "walls": ["A-WALL", "PAREDES", "WALLS", "WALL"],
            "doors": ["A-DOOR", "PORTAS", "DOORS", "DOOR"],
            "windows": ["A-GLAZ", "JANELAS", "WINDOWS", "WINDOW"],
            "floor": ["A-FLOR", "PISO", "FLOOR"],
        },
        "materials": {
            "wall_color": [200, 200, 200, 255],
            "floor_color": [180, 160, 140, 255],
            "ceiling_color": [240, 240, 240, 255],
            "door_color": [139, 90, 43, 255],
            "window_color": [173, 216, 230, 128],
        },
    }

    if config_path is None:
        return defaults

    path = Path(config_path)
    if not path.exists():
        return defaults

    with open(path, "r", encoding="utf-8") as f:
        user_cfg = yaml.safe_load(f) or {}

    merged = {**defaults, **user_cfg}
    if "layer_mapping" in user_cfg:
        merged["layer_mapping"] = {**defaults["layer_mapping"], **user_cfg["layer_mapping"]}
    if "materials" in user_cfg:
        merged["materials"] = {**defaults["materials"], **user_cfg["materials"]}

    return merged
