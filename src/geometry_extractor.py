"""
Geometry extractor module.
Converts DXF entities into Shapely geometries grouped by architectural category
(walls, doors, windows, floor outline).
"""

from __future__ import annotations

import math
from dataclasses import dataclass, field
from typing import Any

import numpy as np
from ezdxf.entities import DXFEntity
from shapely.geometry import (
    LineString,
    MultiLineString,
    MultiPolygon,
    Point,
    Polygon,
    box,
)
from shapely.ops import linemerge, polygonize, unary_union

from .dxf_parser import ParsedDXF


@dataclass
class WallSegment:
    """A single wall represented as a center-line plus thickness."""

    line: LineString
    thickness: float

    @property
    def polygon(self) -> Polygon:
        return self.line.buffer(self.thickness / 2, cap_style="flat")


@dataclass
class Opening:
    """A door or window opening defined by position, width, and height info."""

    position: Point
    width: float
    height: float
    sill_height: float = 0.0
    kind: str = "door"


@dataclass
class FloorPlanGeometry:
    """All extracted 2D geometries ready for 3D generation."""

    walls: list[WallSegment] = field(default_factory=list)
    doors: list[Opening] = field(default_factory=list)
    windows: list[Opening] = field(default_factory=list)
    floor_outline: Polygon | None = None
    wall_unions: MultiPolygon | Polygon | None = None


def _entity_to_lines(entity: DXFEntity, scale: float) -> list[LineString]:
    """Convert a DXF entity to a list of Shapely LineStrings."""
    dtype = entity.dxftype()
    lines: list[LineString] = []

    if dtype == "LINE":
        start = entity.dxf.start
        end = entity.dxf.end
        coords = [(start.x * scale, start.y * scale), (end.x * scale, end.y * scale)]
        ls = LineString(coords)
        if ls.length > 1e-6:
            lines.append(ls)

    elif dtype in ("LWPOLYLINE", "POLYLINE"):
        try:
            if dtype == "LWPOLYLINE":
                pts = list(entity.get_points(format="xy"))
            else:
                pts = [(v.dxf.location.x, v.dxf.location.y) for v in entity.vertices]
            pts = [(x * scale, y * scale) for x, y in pts]
            if len(pts) >= 2:
                if getattr(entity.dxf, "flags", 0) & 1 or (
                    dtype == "LWPOLYLINE" and entity.closed
                ):
                    pts.append(pts[0])
                ls = LineString(pts)
                if ls.length > 1e-6:
                    lines.append(ls)
        except Exception:
            pass

    elif dtype == "ARC":
        cx, cy = entity.dxf.center.x * scale, entity.dxf.center.y * scale
        r = entity.dxf.radius * scale
        start_angle = math.radians(entity.dxf.start_angle)
        end_angle = math.radians(entity.dxf.end_angle)
        if end_angle <= start_angle:
            end_angle += 2 * math.pi
        n_pts = max(8, int((end_angle - start_angle) / (math.pi / 18)))
        angles = np.linspace(start_angle, end_angle, n_pts)
        pts = [(cx + r * math.cos(a), cy + r * math.sin(a)) for a in angles]
        if len(pts) >= 2:
            lines.append(LineString(pts))

    elif dtype == "CIRCLE":
        cx, cy = entity.dxf.center.x * scale, entity.dxf.center.y * scale
        r = entity.dxf.radius * scale
        angles = np.linspace(0, 2 * math.pi, 64)
        pts = [(cx + r * math.cos(a), cy + r * math.sin(a)) for a in angles]
        pts.append(pts[0])
        lines.append(LineString(pts))

    elif dtype == "ELLIPSE":
        try:
            cx, cy = entity.dxf.center.x * scale, entity.dxf.center.y * scale
            major = entity.dxf.major_axis
            mx, my = major.x * scale, major.y * scale
            ratio = entity.dxf.ratio
            a_len = math.sqrt(mx**2 + my**2)
            b_len = a_len * ratio
            rot = math.atan2(my, mx)
            angles = np.linspace(0, 2 * math.pi, 64)
            pts = []
            for ang in angles:
                x = a_len * math.cos(ang)
                y = b_len * math.sin(ang)
                rx = cx + x * math.cos(rot) - y * math.sin(rot)
                ry = cy + x * math.sin(rot) + y * math.cos(rot)
                pts.append((rx, ry))
            pts.append(pts[0])
            lines.append(LineString(pts))
        except Exception:
            pass

    return lines


def _entity_to_points(entity: DXFEntity, scale: float) -> list[tuple[float, float]]:
    """Extract representative points from a DXF entity (for INSERT blocks)."""
    dtype = entity.dxftype()
    if dtype == "INSERT":
        pos = entity.dxf.insert
        return [(pos.x * scale, pos.y * scale)]
    return []


def _estimate_opening_width(
    entity: DXFEntity, scale: float, default: float = 0.9
) -> float:
    """Try to estimate door/window width from block scale or attributes."""
    if entity.dxftype() == "INSERT":
        try:
            sx = getattr(entity.dxf, "xscale", 1.0) * scale
            return abs(sx) if abs(sx) > 0.1 else default
        except Exception:
            pass
    return default


def _derive_floor_outline(wall_segments: list[WallSegment]) -> Polygon | None:
    """Compute the floor outline from the convex hull of all wall geometry."""
    if not wall_segments:
        return None
    all_geom = unary_union([ws.polygon for ws in wall_segments])
    if all_geom.is_empty:
        return None

    try:
        merged = linemerge([ws.line for ws in wall_segments])
        if isinstance(merged, MultiLineString):
            polys = list(polygonize(merged.geoms))
        else:
            polys = list(polygonize([merged]))

        if polys:
            return unary_union(polys).convex_hull
    except Exception:
        pass

    return all_geom.convex_hull


def extract_geometry(parsed: ParsedDXF, config: dict[str, Any]) -> FloorPlanGeometry:
    """
    Main extraction function. Takes parsed DXF data and config,
    returns FloorPlanGeometry with walls, doors, windows, and floor outline.
    """
    scale = config.get("scale_factor", 1.0)
    wall_thickness = config.get("wall_thickness", 0.15)
    door_height = config.get("door_height", 2.1)
    window_height = config.get("window_height", 1.2)
    window_sill = config.get("window_sill_height", 0.9)
    mapping = config.get("layer_mapping", {})

    result = FloorPlanGeometry()

    # --- Walls ---
    wall_entities = parsed.entities_for_layers(mapping.get("walls", []))
    for ent in wall_entities:
        for ls in _entity_to_lines(ent, scale):
            result.walls.append(WallSegment(line=ls, thickness=wall_thickness))

    # --- Doors ---
    door_entities = parsed.entities_for_layers(mapping.get("doors", []))
    for ent in door_entities:
        points = _entity_to_points(ent, scale)
        if points:
            for px, py in points:
                w = _estimate_opening_width(ent, scale, default=0.9)
                result.doors.append(Opening(
                    position=Point(px, py),
                    width=w,
                    height=door_height,
                    sill_height=0.0,
                    kind="door",
                ))
        else:
            for ls in _entity_to_lines(ent, scale):
                mid = ls.interpolate(0.5, normalized=True)
                w = ls.length if ls.length > 0.2 else 0.9
                result.doors.append(Opening(
                    position=mid,
                    width=w,
                    height=door_height,
                    sill_height=0.0,
                    kind="door",
                ))

    # --- Windows ---
    window_entities = parsed.entities_for_layers(mapping.get("windows", []))
    for ent in window_entities:
        points = _entity_to_points(ent, scale)
        if points:
            for px, py in points:
                w = _estimate_opening_width(ent, scale, default=1.2)
                result.windows.append(Opening(
                    position=Point(px, py),
                    width=w,
                    height=window_height,
                    sill_height=window_sill,
                    kind="window",
                ))
        else:
            for ls in _entity_to_lines(ent, scale):
                mid = ls.interpolate(0.5, normalized=True)
                w = ls.length if ls.length > 0.2 else 1.2
                result.windows.append(Opening(
                    position=mid,
                    width=w,
                    height=window_height,
                    sill_height=window_sill,
                    kind="window",
                ))

    # --- Floor outline ---
    floor_entities = parsed.entities_for_layers(mapping.get("floor", []))
    if floor_entities:
        floor_lines: list[LineString] = []
        for ent in floor_entities:
            floor_lines.extend(_entity_to_lines(ent, scale))
        if floor_lines:
            merged = linemerge(floor_lines)
            polys = list(polygonize([merged] if not hasattr(merged, "geoms") else merged.geoms))
            if polys:
                result.floor_outline = unary_union(polys)
            else:
                result.floor_outline = unary_union(floor_lines).convex_hull

    if result.floor_outline is None:
        result.floor_outline = _derive_floor_outline(result.walls)

    # Precompute wall union
    if result.walls:
        result.wall_unions = unary_union([ws.polygon for ws in result.walls])

    return result
