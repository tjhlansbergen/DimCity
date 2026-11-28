#!/usr/bin/env python3
"""Deterministically replace Land tiles with clustered Forest and Mountains."""

import argparse
import hashlib
import math
import os
import re
import tempfile
from functools import lru_cache
from pathlib import Path

FOREST_SHARE = 0.20
MOUNTAIN_SHARE = 0.10
LAND_TILE = re.compile(
    r"(?m)^(  \? X: (-?\d+)\n    Y: (-?\d+)\n  : BuildingType: )Land(?=\r?$)"
)


@lru_cache(maxsize=None)
def lattice_value(seed: int, terrain: str, x: int, y: int) -> float:
    key = f"{seed}:{terrain}:{x}:{y}".encode("utf-8")
    return int.from_bytes(hashlib.sha256(key).digest()[:8], "big") / 2**64


def smooth(value: float) -> float:
    return value * value * (3 - 2 * value)


def value_noise(x: int, y: int, scale: int, seed: int, terrain: str) -> float:
    grid_x, grid_y = x / scale, y / scale
    x0, y0 = math.floor(grid_x), math.floor(grid_y)
    tx, ty = smooth(grid_x - x0), smooth(grid_y - y0)
    top = (
        lattice_value(seed, terrain, x0, y0) * (1 - tx)
        + lattice_value(seed, terrain, x0 + 1, y0) * tx
    )
    bottom = (
        lattice_value(seed, terrain, x0, y0 + 1) * (1 - tx)
        + lattice_value(seed, terrain, x0 + 1, y0 + 1) * tx
    )
    return top * (1 - ty) + bottom * ty


def terrain_score(x: int, y: int, seed: int, terrain: str, scale: int) -> float:
    broad = value_noise(x, y, scale, seed, terrain)
    detail = value_noise(x, y, scale // 3, seed, f"{terrain}-detail")
    return 0.72 * broad + 0.28 * detail


def select_tiles(
    tiles: list[tuple[int, int]], count: int, seed: int, terrain: str, scale: int
) -> set[tuple[int, int]]:
    ranked = sorted(
        tiles,
        key=lambda tile: (
            -terrain_score(tile[0], tile[1], seed, terrain, scale),
            tile,
        ),
    )
    return set(ranked[:count])


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("input", type=Path, help="land-only DimCity YAML map")
    parser.add_argument(
        "--output",
        type=Path,
        help="output YAML path (default: <input>-decorated.yaml)",
    )
    parser.add_argument("--seed", type=int, default=0, help="deterministic terrain seed")
    parser.add_argument(
        "--force",
        action="store_true",
        help="overwrite the output file if it already exists",
    )
    args = parser.parse_args()
    source = args.input.expanduser()
    output = (
        args.output.expanduser()
        if args.output
        else source.with_name(f"{source.stem}-decorated{source.suffix}")
    )
    text = source.read_text(encoding="utf-8")

    matches = list(LAND_TILE.finditer(text))
    land_tiles = [(int(match.group(2)), int(match.group(3))) for match in matches]
    if not land_tiles:
        parser.error(f"{source} contains no serialized Land tiles")
    if len(land_tiles) != len(set(land_tiles)):
        parser.error(f"{source} contains duplicate Land tile coordinates")

    forest_count = int(len(land_tiles) * FOREST_SHARE + 0.5)
    mountain_count = int(len(land_tiles) * MOUNTAIN_SHARE + 0.5)
    forests = select_tiles(land_tiles, forest_count, args.seed, "forest", 42)
    remaining = [tile for tile in land_tiles if tile not in forests]
    mountains = select_tiles(remaining, mountain_count, args.seed, "mountain", 60)
    terrain = {
        **dict.fromkeys(forests, "Forest"),
        **dict.fromkeys(mountains, "Mountains"),
    }

    def replace_type(match: re.Match[str]) -> str:
        tile = (int(match.group(2)), int(match.group(3)))
        return f"{match.group(1)}{terrain.get(tile, 'Land')}"

    result = LAND_TILE.sub(replace_type, text)
    if output.exists() and not args.force:
        parser.error(f"{output} already exists; pass --force to overwrite it")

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
            stream.write(result)
        os.replace(temp_path, output)
    finally:
        if temp_path is not None:
            temp_path.unlink(missing_ok=True)

    print(
        f"Decorated {len(land_tiles):,} Land tiles: "
        f"{forest_count:,} Forest ({forest_count / len(land_tiles):.1%}), "
        f"{mountain_count:,} Mountains ({mountain_count / len(land_tiles):.1%}); "
        f"seed={args.seed}. Wrote {output}"
    )


if __name__ == "__main__":
    main()
