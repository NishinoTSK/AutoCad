"""
3D model generator module.
Extrudes 2D floor-plan geometry into a trimesh.Scene with walls, floor, ceiling,
and openings for doors/windows.
"""

from __future__ import annotations

import logging
from typing import Any

import numpy as np
import trimesh
from shapely.geometry import MultiPolygon, Polygon

from .geometry_extractor import FloorPlanGeometry, Opening, WallSegment

logger = logging.getLogger(__name__)


def _color_to_rgba(color_list: list[int]) -> np.ndarray:
    c = np.array(color_list[:4], dtype=np.uint8)
    if len(c) < 4:
        c = np.append(c, [255])
    return c


def _extrude_polygon(
    polygon: Polygon,
    height: float,
    z_offset: float = 0.0,
    color: np.ndarray | None = None,
) -> trimesh.Trimesh | None:
    """Extrude a Shapely polygon to a 3D mesh at the given Z offset."""
    if polygon is None or polygon.is_empty or not polygon.is_valid:
        return None
    try:
        polygon = polygon.buffer(0)
        if polygon.is_empty:
            return None

        if isinstance(polygon, MultiPolygon):
            meshes = []
            for p in polygon.geoms:
                m = _extrude_polygon(p, height, z_offset, color)
                if m is not None:
                    meshes.append(m)
            if meshes:
                return trimesh.util.concatenate(meshes)
            return None

        mesh = trimesh.creation.extrude_polygon(polygon, height)
        if z_offset != 0.0:
            mesh.apply_translation([0, 0, z_offset])
        if color is not None:
            mesh.visual.face_colors = np.tile(color, (len(mesh.faces), 1))
        return mesh
    except Exception as exc:
        logger.debug(f"Extrusion failed: {exc}")
        return None


def _find_nearest_wall_segment(
    opening: Opening, walls: list[WallSegment]
) -> WallSegment | None:
    """Find the wall segment closest to an opening's position."""
    if not walls:
        return None
    best = None
    best_dist = float("inf")
    for ws in walls:
        d = ws.line.distance(opening.position)
        if d < best_dist:
            best_dist = d
            best = ws
    return best


def _cut_opening_in_wall(
    wall_polygon: Polygon,
    opening: Opening,
    wall_segment: WallSegment,
    wall_height: float,
) -> tuple[list[trimesh.Trimesh], Polygon]:
    """
    Cut an opening from a wall and return (3D pieces, remaining 2D polygon).

    The wall is split into:
    - Below the opening (sill, only for windows)
    - The opening gap (empty)
    - Above the opening (lintel)
    """
    meshes: list[trimesh.Trimesh] = []

    proj = wall_segment.line.project(opening.position)
    center_pt = wall_segment.line.interpolate(proj)
    cx, cy = center_pt.x, center_pt.y
    half_w = opening.width / 2
    thick = wall_segment.thickness

    dx, dy = 0.0, 0.0
    coords = list(wall_segment.line.coords)
    if len(coords) >= 2:
        p0, p1 = np.array(coords[0]), np.array(coords[1])
        direction = p1 - p0
        length = np.linalg.norm(direction)
        if length > 1e-9:
            direction = direction / length
            dx, dy = direction[0], direction[1]

    nx, ny = -dy, dx

    cut_box = Polygon([
        (cx + dx * half_w + nx * thick, cy + dy * half_w + ny * thick),
        (cx + dx * half_w - nx * thick, cy + dy * half_w - ny * thick),
        (cx - dx * half_w - nx * thick, cy - dy * half_w - ny * thick),
        (cx - dx * half_w + nx * thick, cy - dy * half_w + ny * thick),
    ])

    remaining = wall_polygon.difference(cut_box)
    if remaining.is_empty:
        remaining = wall_polygon

    return meshes, remaining


def generate_3d_model(
    geometry: FloorPlanGeometry, config: dict[str, Any]
) -> trimesh.Scene:
    """
    Generate a complete 3D scene from extracted floor-plan geometry.

    Parameters
    ----------
    geometry : FloorPlanGeometry from the geometry extractor
    config   : configuration dictionary

    Returns
    -------
    trimesh.Scene containing walls, floor, ceiling, etc.
    """
    scene = trimesh.Scene()

    wall_height = config.get("wall_height", 2.8)
    door_height = config.get("door_height", 2.1)
    window_height = config.get("window_height", 1.2)
    window_sill = config.get("window_sill_height", 0.9)
    floor_thickness = config.get("floor_thickness", 0.05)
    add_ceiling = config.get("ceiling", True)

    materials = config.get("materials", {})
    wall_color = _color_to_rgba(materials.get("wall_color", [200, 200, 200, 255]))
    floor_color = _color_to_rgba(materials.get("floor_color", [180, 160, 140, 255]))
    ceiling_color = _color_to_rgba(materials.get("ceiling_color", [240, 240, 240, 255]))

    all_openings: list[Opening] = geometry.doors + geometry.windows

    # --- Walls with openings ---
    for i, ws in enumerate(geometry.walls):
        wall_poly = ws.polygon
        if wall_poly is None or wall_poly.is_empty:
            continue

        nearby_openings = [
            op for op in all_openings if ws.line.distance(op.position) < ws.thickness * 3 + op.width
        ]

        if not nearby_openings:
            mesh = _extrude_polygon(wall_poly, wall_height, color=wall_color)
            if mesh:
                scene.add_geometry(mesh, node_name=f"wall_{i}")
            continue

        remaining_poly = wall_poly
        for op in nearby_openings:
            _, remaining_poly = _cut_opening_in_wall(
                remaining_poly, op, ws, wall_height
            )

        if remaining_poly.is_empty or not remaining_poly.is_valid:
            remaining_poly = remaining_poly.buffer(0)

        cut_regions = wall_poly.difference(remaining_poly)

        full_wall_mesh = _extrude_polygon(remaining_poly, wall_height, color=wall_color)
        if full_wall_mesh:
            scene.add_geometry(full_wall_mesh, node_name=f"wall_{i}")

        if not cut_regions.is_empty:
            for op in nearby_openings:
                proj = ws.line.project(op.position)
                center_pt = ws.line.interpolate(proj)
                cx, cy = center_pt.x, center_pt.y
                half_w = op.width / 2
                thick = ws.thickness

                coords = list(ws.line.coords)
                dx, dy = 1.0, 0.0
                if len(coords) >= 2:
                    p0, p1 = np.array(coords[0]), np.array(coords[1])
                    d = p1 - p0
                    ln = np.linalg.norm(d)
                    if ln > 1e-9:
                        dx, dy = d[0] / ln, d[1] / ln
                nx, ny = -dy, dx

                cut_box_poly = Polygon([
                    (cx + dx * half_w + nx * thick, cy + dy * half_w + ny * thick),
                    (cx + dx * half_w - nx * thick, cy + dy * half_w - ny * thick),
                    (cx - dx * half_w - nx * thick, cy - dy * half_w - ny * thick),
                    (cx - dx * half_w + nx * thick, cy - dy * half_w + ny * thick),
                ])

                overlap = wall_poly.intersection(cut_box_poly)
                if overlap.is_empty:
                    continue

                if op.kind == "window":
                    sill_mesh = _extrude_polygon(
                        overlap, op.sill_height, z_offset=0.0, color=wall_color
                    )
                    if sill_mesh:
                        scene.add_geometry(sill_mesh, node_name=f"wall_{i}_sill")

                    lintel_h = wall_height - (op.sill_height + op.height)
                    if lintel_h > 0.01:
                        lintel_mesh = _extrude_polygon(
                            overlap,
                            lintel_h,
                            z_offset=op.sill_height + op.height,
                            color=wall_color,
                        )
                        if lintel_mesh:
                            scene.add_geometry(lintel_mesh, node_name=f"wall_{i}_lintel")
                else:
                    lintel_h = wall_height - op.height
                    if lintel_h > 0.01:
                        lintel_mesh = _extrude_polygon(
                            overlap,
                            lintel_h,
                            z_offset=op.height,
                            color=wall_color,
                        )
                        if lintel_mesh:
                            scene.add_geometry(lintel_mesh, node_name=f"wall_{i}_door_lintel")

    # --- Floor ---
    if geometry.floor_outline is not None and not geometry.floor_outline.is_empty:
        floor_mesh = _extrude_polygon(
            geometry.floor_outline,
            floor_thickness,
            z_offset=-floor_thickness,
            color=floor_color,
        )
        if floor_mesh:
            scene.add_geometry(floor_mesh, node_name="floor")

    # --- Ceiling ---
    if add_ceiling and geometry.floor_outline is not None and not geometry.floor_outline.is_empty:
        ceiling_mesh = _extrude_polygon(
            geometry.floor_outline,
            floor_thickness,
            z_offset=wall_height,
            color=ceiling_color,
        )
        if ceiling_mesh:
            scene.add_geometry(ceiling_mesh, node_name="ceiling")

    if len(scene.graph.nodes) <= 1:
        logger.warning(
            "No 3D geometry was generated. "
            "Check that your DXF layers match the config layer_mapping."
        )

    return scene
