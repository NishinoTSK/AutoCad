"""
Exporter module.
Saves trimesh.Scene to various 3D file formats for game-engine import.
"""

from __future__ import annotations

import logging
from pathlib import Path

import trimesh

logger = logging.getLogger(__name__)

SUPPORTED_FORMATS = {
    "glb": "GLB (glTF Binary) - recommended for Unity/Unreal",
    "gltf": "glTF - standard 3D interchange format",
    "obj": "Wavefront OBJ - widely supported",
    "stl": "STL - simple mesh format",
    "ply": "PLY - Polygon File Format",
}


def export_scene(
    scene: trimesh.Scene,
    output_path: str | Path,
    file_format: str | None = None,
) -> Path:
    """
    Export a trimesh Scene to a 3D file.

    Parameters
    ----------
    scene       : the 3D scene to export
    output_path : destination file path
    file_format : force a format (glb, gltf, obj, stl, ply).
                  If None, inferred from output_path extension.

    Returns
    -------
    Path to the exported file
    """
    output_path = Path(output_path)
    output_path.parent.mkdir(parents=True, exist_ok=True)

    if file_format is None:
        ext = output_path.suffix.lstrip(".").lower()
        file_format = ext if ext else "glb"

    file_format = file_format.lower()
    if file_format not in SUPPORTED_FORMATS:
        raise ValueError(
            f"Unsupported format '{file_format}'. "
            f"Choose from: {', '.join(SUPPORTED_FORMATS.keys())}"
        )

    if not output_path.suffix:
        output_path = output_path.with_suffix(f".{file_format}")

    geom_count = sum(1 for _ in scene.geometry)
    if geom_count == 0:
        raise RuntimeError(
            "Scene has no geometry to export. "
            "Check that DXF layers match your config layer_mapping."
        )

    logger.info(f"Exporting {geom_count} objects to {output_path} ({file_format})")

    if file_format in ("glb", "gltf"):
        data = scene.export(file_type=file_format)
        with open(output_path, "wb") as f:
            f.write(data)
    elif file_format == "obj":
        combined = scene.to_geometry()
        if isinstance(combined, trimesh.Scene):
            meshes = list(combined.geometry.values())
            if meshes:
                combined = trimesh.util.concatenate(meshes)
            else:
                raise RuntimeError("No meshes to export.")
        data = combined.export(file_type="obj")
        with open(output_path, "w", encoding="utf-8") as f:
            f.write(data)
    elif file_format == "stl":
        combined = scene.to_geometry()
        if isinstance(combined, trimesh.Scene):
            meshes = list(combined.geometry.values())
            if meshes:
                combined = trimesh.util.concatenate(meshes)
            else:
                raise RuntimeError("No meshes to export.")
        data = combined.export(file_type="stl")
        with open(output_path, "wb") as f:
            f.write(data)
    elif file_format == "ply":
        combined = scene.to_geometry()
        if isinstance(combined, trimesh.Scene):
            meshes = list(combined.geometry.values())
            if meshes:
                combined = trimesh.util.concatenate(meshes)
            else:
                raise RuntimeError("No meshes to export.")
        data = combined.export(file_type="ply")
        with open(output_path, "wb") as f:
            f.write(data)

    logger.info(f"Export complete: {output_path}")
    return output_path
