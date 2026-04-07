"""
DXF/DWG parser module.
Reads AutoCAD files and groups entities by layer name.
"""

from __future__ import annotations

import sys
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any

import ezdxf
from ezdxf.document import Drawing
from ezdxf.entities import DXFEntity
from ezdxf.layouts import Modelspace


SUPPORTED_ENTITY_TYPES = (
    "LINE",
    "LWPOLYLINE",
    "POLYLINE",
    "ARC",
    "CIRCLE",
    "ELLIPSE",
    "SPLINE",
    "INSERT",
)


@dataclass
class ParsedDXF:
    """Container for parsed DXF data."""

    doc: Drawing
    layers: dict[str, list[DXFEntity]] = field(default_factory=dict)
    layer_names: list[str] = field(default_factory=list)
    units: str = "unknown"

    def entities_for_layers(self, layer_names: list[str]) -> list[DXFEntity]:
        """Return all entities belonging to any of the given layer names (case-insensitive)."""
        result: list[DXFEntity] = []
        target = {n.upper() for n in layer_names}
        for name, entities in self.layers.items():
            if name.upper() in target:
                result.extend(entities)
        return result


def _detect_units(doc: Drawing) -> str:
    """Best-effort detection of drawing units from the INSUNITS header variable."""
    unit_map = {
        0: "unitless",
        1: "inches",
        2: "feet",
        3: "miles",
        4: "millimeters",
        5: "centimeters",
        6: "meters",
        7: "kilometers",
    }
    try:
        insunits = doc.header.get("$INSUNITS", 0)
        return unit_map.get(insunits, "unknown")
    except Exception:
        return "unknown"


def _convert_dwg_to_dxf(dwg_path: Path) -> Path:
    """
    Convert a DWG file to DXF using ODA File Converter via ezdxf's odafc addon.
    Falls back to error message if ODA is not installed.
    """
    try:
        from ezdxf.addons import odafc

        dxf_path = dwg_path.with_suffix(".dxf")
        odafc.convert(str(dwg_path), str(dxf_path))
        return dxf_path
    except ImportError:
        raise RuntimeError(
            "DWG support requires ODA File Converter.\n"
            "Download free from: https://www.opendesign.com/guestfiles/oda_file_converter\n"
            "After installing, ezdxf will detect it automatically."
        )
    except Exception as exc:
        raise RuntimeError(f"Failed to convert DWG to DXF: {exc}") from exc


def parse_file(filepath: str | Path) -> ParsedDXF:
    """
    Parse a DXF or DWG file and return grouped entities.

    Parameters
    ----------
    filepath : path to .dxf or .dwg file

    Returns
    -------
    ParsedDXF with entities grouped by layer name
    """
    filepath = Path(filepath)
    if not filepath.exists():
        raise FileNotFoundError(f"File not found: {filepath}")

    suffix = filepath.suffix.lower()
    if suffix == ".dwg":
        filepath = _convert_dwg_to_dxf(filepath)
    elif suffix != ".dxf":
        raise ValueError(f"Unsupported file format: {suffix}. Use .dxf or .dwg")

    try:
        doc = ezdxf.readfile(str(filepath))
    except IOError:
        raise IOError(f"Cannot read file: {filepath}")
    except ezdxf.DXFStructureError:
        raise ValueError(f"Invalid or corrupted DXF file: {filepath}")

    msp: Modelspace = doc.modelspace()
    layers: dict[str, list[DXFEntity]] = {}

    for entity in msp:
        if entity.dxftype() not in SUPPORTED_ENTITY_TYPES:
            continue
        layer_name = entity.dxf.layer
        layers.setdefault(layer_name, []).append(entity)

    layer_names = sorted(layers.keys())
    units = _detect_units(doc)

    return ParsedDXF(
        doc=doc,
        layers=layers,
        layer_names=layer_names,
        units=units,
    )


def list_layers(filepath: str | Path) -> list[dict[str, Any]]:
    """
    List all layers and their entity counts from a DXF/DWG file.
    Useful for the user to configure layer_mapping in config.yaml.
    """
    parsed = parse_file(filepath)
    result = []
    for name in parsed.layer_names:
        entities = parsed.layers[name]
        type_counts: dict[str, int] = {}
        for e in entities:
            t = e.dxftype()
            type_counts[t] = type_counts.get(t, 0) + 1
        result.append({
            "layer": name,
            "entity_count": len(entities),
            "entity_types": type_counts,
        })
    return result
