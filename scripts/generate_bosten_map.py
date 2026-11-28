#!/usr/bin/env python3
"""Generate a deterministic 400x300 Land-and-water map for Bosten."""

import argparse
import math
import os
import tempfile
from pathlib import Path

WIDTH = 400
HEIGHT = 300
BLOBS = [
    (112, 94, 83, 60, 0.2), (155, 132, 67, 48, 1.3), (77, 145, 45, 37, 2.1),
    (290, 205, 65, 48, 0.8), (270, 191, 42, 36, 2.4),
    (280, 62, 47, 33, 1.6), (47, 225, 40, 28, 2.8),
    (204, 236, 48, 33, 0.5), (362, 139, 27, 22, 1.9), (218, 37, 28, 19, 3.2),
    (15, 100, 20, 14, 0.9), (24, 260, 19, 13, 2.3), (344, 258, 23, 16, 1.2),
    (174, 280, 18, 12, 2.9), (385, 42, 13, 10, 0.4), (116, 228, 23, 16, 1.7),
    (329, 112, 19, 13, 2.6), (243, 280, 15, 11, 0.3), (60, 35, 16, 11, 1.1),
]
LAKES = [
    (132, 88, 10, 7), (303, 205, 12, 8), (50, 224, 6, 5),
    (279, 61, 7, 5), (211, 236, 8, 5), (161, 137, 6, 4),
]


def create_land() -> set[tuple[int, int]]:
    scores = []
    for y in range(HEIGHT):
        for x in range(WIDTH):
            best = -10.0
            for cx, cy, rx, ry, phase in BLOBS:
                dx, dy = (x - cx) / rx, (y - cy) / ry
                radius, angle = math.hypot(dx, dy), math.atan2(dy, dx)
                boundary = (
                    1
                    + 0.075 * math.sin(3 * angle + phase)
                    + 0.045 * math.sin(7 * angle - 2 * phase)
                    + 0.02 * math.sin(11 * angle + phase)
                    + 0.018 * math.sin(x * 0.087 + phase) * math.sin(y * 0.103 - phase)
                    + 0.012 * math.sin(x * 0.041 - y * 0.067 + phase)
                )
                best = max(best, boundary - radius)
            scores.append(best)

    low, high = -1.0, 1.0
    for _ in range(32):
        threshold = (low + high) / 2
        if sum(score >= threshold for score in scores) > 62_000:
            low = threshold
        else:
            high = threshold

    land = {
        (index % WIDTH, index // WIDTH)
        for index, score in enumerate(scores)
        if score >= high
    }

    for x, y in tuple(land):
        first_river = 112 + 20 * math.sin(x / 39) + 7 * math.sin(x / 13)
        second_river = 211 + 13 * math.sin(x / 31 + 1.4)
        if abs(y - first_river) <= 1.5 or abs(y - second_river) <= 1.1:
            land.discard((x, y))

    for cx, cy, rx, ry in LAKES:
        for x, y in tuple(land):
            if ((x - cx) / rx) ** 2 + ((y - cy) / ry) ** 2 < 1:
                land.discard((x, y))

    return land


def serialize(land: set[tuple[int, int]]) -> str:
    lines = ["Name: Bosten", "Tiles:"]
    for x, y in sorted(land, key=lambda point: (point[1], point[0])):
        lines.extend(
            (
                f"  ? X: {x}",
                f"    Y: {y}",
                "  : BuildingType: Land",
                "    HasPower: false",
            )
        )
    return "\n".join(lines) + "\n"


def main() -> None:
    default_path = Path.home() / ".config" / ".dimcity" / "Bosten.yaml"
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--output",
        type=Path,
        default=default_path,
        help=f"output YAML path (default: {default_path})",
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

    land = create_land()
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
        f"Wrote {len(land):,} Land tiles "
        f"({len(land) / (WIDTH * HEIGHT):.2%} coverage) to {output}"
    )


if __name__ == "__main__":
    main()
