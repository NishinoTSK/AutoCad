"""
Generate a sample floor-plan DXF file for testing the pipeline.
Creates a small apartment with walls, a door, and two windows.

Usage:
    python examples/create_sample_dxf.py
"""

import ezdxf


def main() -> None:
    doc = ezdxf.new(dxfversion="R2010")
    doc.header["$INSUNITS"] = 6  # meters

    doc.layers.add("PAREDES", color=7)
    doc.layers.add("PORTAS", color=1)
    doc.layers.add("JANELAS", color=5)

    msp = doc.modelspace()

    # Outer walls (10m x 8m rectangle)
    msp.add_lwpolyline(
        [(0, 0), (10, 0), (10, 8), (0, 8), (0, 0)],
        dxfattribs={"layer": "PAREDES"},
    )

    # Internal wall dividing into two rooms (vertical at x=5)
    msp.add_line((5, 0), (5, 8), dxfattribs={"layer": "PAREDES"})

    # Internal wall dividing left room (horizontal at y=4, from x=0 to x=5)
    msp.add_line((0, 4), (5, 4), dxfattribs={"layer": "PAREDES"})

    # Door in internal vertical wall (gap at y=3 to y=4)
    # Represented as a line on the PORTAS layer
    msp.add_line((5, 3), (5, 4), dxfattribs={"layer": "PORTAS"})

    # Door in internal horizontal wall (gap at x=2 to x=3)
    msp.add_line((2, 4), (3, 4), dxfattribs={"layer": "PORTAS"})

    # Window on south wall (x=1.5 to x=3.5)
    msp.add_line((1.5, 0), (3.5, 0), dxfattribs={"layer": "JANELAS"})

    # Window on east wall (y=2 to y=4)
    msp.add_line((10, 2), (10, 4), dxfattribs={"layer": "JANELAS"})

    # Window on north wall (x=6 to x=8)
    msp.add_line((6, 8), (8, 8), dxfattribs={"layer": "JANELAS"})

    out_path = "examples/sample_floorplan.dxf"
    doc.saveas(out_path)
    print(f"Sample floor plan saved to: {out_path}")
    print(
        "\nTo convert:\n"
        f"  python main.py {out_path} -o examples/sample_output.glb\n"
        f"  python main.py {out_path} --list-layers"
    )


if __name__ == "__main__":
    main()
