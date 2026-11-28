#!/usr/bin/env python3
"""Generate a 300x200 Amsterdim island with several peninsulas."""

import argparse
import math
import os
import tempfile
from pathlib import Path

WIDTH = 300
HEIGHT = 200
LAND_TILE_COUNT = 27_000
BLOBS = [
    (150, 103, 72, 49, 0.2),
    (151, 65, 37, 34, 1.3), (153, 32, 22, 21, 2.1),
    (105, 69, 38, 25, 2.8), (77, 51, 22, 16, 0.7),
    (207, 77, 39, 25, 1.9), (244, 59, 24, 17, 3.2),
    (221, 119, 38, 24, 0.5), (256, 138, 22, 16, 2.5),
    (168, 146, 34, 28, 1.1), (184, 176, 20, 14, 2.3),
    (91, 128, 40, 22, 3.4), (56, 144, 23, 16, 1.6),
]


def land_tiles() -> set[tuple[int, int]]:
    scores = []
    for y in range(HEIGHT):
        for x in range(WIDTH):
            best = -10.0
            for cx, cy, rx, ry, phase in BLOBS:
                dx, dy = (x - cx) / rx, (y - cy) / ry
                radius, angle = math.hypot(dx, dy), math.atan2(dy, dx)
                boundary = (
                    1
                    + 0.065 * math.sin(3 * angle + phase)
                    + 0.04 * math.sin(5 * angle - 2 * phase)
                    + 0.02 * math.sin(9 * angle + phase)
                    + 0.015 * math.sin(x * 0.071 + phase) * math.sin(y * 0.093 - phase)
                )
                best = max(best, boundary - radius)
            scores.append(best)

    selected = sorted(
        range(WIDTH * HEIGHT),
        key=lambda index: (-scores[index], index),
    )[:LAND_TILE_COUNT]
    return {(index % WIDTH, index // WIDTH) for index in selected}


def serialize(land: set[tuple[int, int]]) -> str:
    lines = ["Name: Amsterdim", "Tiles:"]
    for x, y in sorted(land, key=lambda point: (point[1], point[0])):
        lines.extend(
            (
                f"  ? X: {x}",
                f"    Y: {y}",
                "  : BuildingType: Land",
                "    HasPower: false",
            )
        )
    lines.append("Day: 0")
    return "\n".join(lines) + "\n"


def main() -> None:
    default_path = Path.home() / ".config" / ".dimcity" / "Amsterdim-land.yaml"
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--output",
        type=Path,
        default=default_path,
        help=f"land-only YAML path (default: {default_path})",
    )
    parser.add_argument(
        "--force",
        action="store_true",
        help="overwrite the output file if it already exists",
    )
    args = parser.parse_args()
    output = args.output.expanduser()

    if output.exists() and not args.force:
        parser.error(f"{output} already exists; pass --force to overwrite it")

    land = land_tiles()
    output.parent.mkdir(parents=True, exist_ok=True)
    temp_path = None
    try:
        with tempfile.NamedTemporaryFile(
            mode="w",
            encoding="utf-8",
            newline="\n",
            dir=output.parent,
            prefix=f"{output.name}.",
            suffix=".tmp",
            delete=False,
        ) as stream:
            temp_path = Path(stream.name)
            stream.write(serialize(land))
        os.replace(temp_path, output)
    finally:
        if temp_path is not None:
            temp_path.unlink(missing_ok=True)

    print(
        f"Wrote {len(land):,} Land tiles in a {WIDTH}x{HEIGHT} map "
        f"({len(land) / (WIDTH * HEIGHT):.1%} coverage) to {output}"
    )


if __name__ == "__main__":
    main()
