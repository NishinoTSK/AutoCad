"""
DXF Floor Plan to 3D Walkthrough Generator
===========================================
Converts AutoCAD floor plans (.dxf/.dwg) into 3D models
ready for walkthrough in Unity or Unreal Engine.

Usage:
    python main.py planta.dxf -o output.glb
    python main.py planta.dxf --list-layers
    python main.py planta.dwg -o scene.obj -f obj --config config.yaml
"""

from __future__ import annotations

import argparse
import logging
import sys
from pathlib import Path

from src.dxf_parser import list_layers, parse_file
from src.geometry_extractor import extract_geometry
from src.model_generator import generate_3d_model
from src.exporter import export_scene, SUPPORTED_FORMATS
from src.utils import load_config


def setup_logging(verbose: bool) -> None:
    level = logging.DEBUG if verbose else logging.INFO
    logging.basicConfig(
        level=level,
        format="%(levelname)s: %(message)s",
    )


def cmd_list_layers(args: argparse.Namespace) -> None:
    """Print layers found in the DXF/DWG file."""
    layers = list_layers(args.input)
    print(f"\nLayers in '{args.input}':")
    print("-" * 60)
    for info in layers:
        types_str = ", ".join(f"{k}:{v}" for k, v in info["entity_types"].items())
        print(f"  {info['layer']:<30} {info['entity_count']:>4} entities  ({types_str})")
    print("-" * 60)
    print(f"Total: {len(layers)} layers")
    print(
        "\nTip: Edit config.yaml 'layer_mapping' to map these layers "
        "to walls/doors/windows/floor categories."
    )


def cmd_convert(args: argparse.Namespace) -> None:
    """Run the full conversion pipeline."""
    logger = logging.getLogger(__name__)

    config = load_config(args.config)

    if args.wall_height:
        config["wall_height"] = args.wall_height
    if args.wall_thickness:
        config["wall_thickness"] = args.wall_thickness
    if args.scale:
        config["scale_factor"] = args.scale
    if args.no_ceiling:
        config["ceiling"] = False

    logger.info(f"Reading: {args.input}")
    parsed = parse_file(args.input)
    logger.info(
        f"Found {len(parsed.layer_names)} layers, "
        f"units: {parsed.units}"
    )

    logger.info("Extracting floor-plan geometry...")
    geometry = extract_geometry(parsed, config)
    logger.info(
        f"Extracted: {len(geometry.walls)} wall segments, "
        f"{len(geometry.doors)} doors, "
        f"{len(geometry.windows)} windows"
    )
    if geometry.floor_outline:
        area = geometry.floor_outline.area
        logger.info(f"Floor area: {area:.2f} m²")

    logger.info("Generating 3D model...")
    scene = generate_3d_model(geometry, config)
    geom_count = sum(1 for _ in scene.geometry)
    logger.info(f"Generated {geom_count} 3D objects")

    output = args.output or Path(args.input).with_suffix(".glb")
    fmt = args.format

    logger.info(f"Exporting to: {output} (format: {fmt or 'auto'})")
    result_path = export_scene(scene, output, file_format=fmt)
    print(f"\nDone! Exported to: {result_path}")
    print(f"File size: {result_path.stat().st_size / 1024:.1f} KB")
    print(
        "\nNext steps:\n"
        "  Unity  -> drag the file into Assets, add Mesh Collider + First Person Controller\n"
        "  Unreal -> import via Content Browser, add collision, use First Person template"
    )


def main() -> None:
    parser = argparse.ArgumentParser(
        description="Convert AutoCAD floor plans to 3D walkthrough models",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog=(
            "Examples:\n"
            "  python main.py planta.dxf -o output.glb\n"
            "  python main.py planta.dxf --list-layers\n"
            "  python main.py planta.dwg -o scene.obj -f obj\n"
            "  python main.py planta.dxf -o output.glb --wall-height 3.0 --scale 0.001"
        ),
    )

    parser.add_argument("input", help="Input DXF or DWG file path")
    parser.add_argument("-o", "--output", help="Output file path (default: <input>.glb)")
    parser.add_argument(
        "-f", "--format",
        choices=list(SUPPORTED_FORMATS.keys()),
        help="Output format (default: inferred from extension)",
    )
    parser.add_argument(
        "-c", "--config",
        default="config.yaml",
        help="Path to config.yaml (default: config.yaml)",
    )
    parser.add_argument("--list-layers", action="store_true", help="List DXF layers and exit")
    parser.add_argument("--wall-height", type=float, help="Override wall height in meters")
    parser.add_argument("--wall-thickness", type=float, help="Override wall thickness in meters")
    parser.add_argument("--scale", type=float, help="Override scale factor (e.g. 0.001 for mm)")
    parser.add_argument("--no-ceiling", action="store_true", help="Skip ceiling generation")
    parser.add_argument("-v", "--verbose", action="store_true", help="Enable debug logging")

    args = parser.parse_args()
    setup_logging(args.verbose)

    if not Path(args.input).exists():
        print(f"Error: File not found: {args.input}", file=sys.stderr)
        sys.exit(1)

    if args.list_layers:
        cmd_list_layers(args)
    else:
        cmd_convert(args)


if __name__ == "__main__":
    main()
