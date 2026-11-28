# Generating DimCity maps

Use two steps: generate a land-only map, then decorate some of its Land tiles
with clustered Forest and Mountains. Water is represented by unassigned
coordinates and is never filled or changed by the decorator.

## 1. Generate a land-only map

The Bosten generator creates its 400x300 land shape:

```bash
python3 scripts/generate_bosten_map.py --output /tmp/Bosten-land.yaml
```

The Amsterdim generator creates a 300x200 island with several peninsulas:

```bash
python3 scripts/generate_amsterdim_map.py \
  --output /tmp/Amsterdim-land.yaml
```

The generator refuses to overwrite an existing file unless `--force` is
provided. To create another land shape, update the corresponding generator's
`BLOBS` and `Name`.

## 2. Add Forest and Mountains

Run the decorator on the land-only YAML:

```bash
python3 scripts/decorate_map.py /tmp/Bosten-land.yaml \
  --output ~/.config/.dimcity/Bosten.yaml
```

For Amsterdim, run:

```bash
python3 scripts/decorate_map.py /tmp/Amsterdim-land.yaml \
  --output ~/.config/.dimcity/Amsterdim.yaml --force
```

The decorator replaces 20% of Land tiles with Forest and another 10% with
Mountains by default. It leaves all unassigned coordinates and other tile
types unchanged. A fixed seed (`0` by default) makes placement reproducible;
use `--seed N` to create a different arrangement. The output defaults to
`<input>-decorated.yaml`. Existing output files are not overwritten unless
`--force` is passed.

Both scripts use only Python's standard library. The decorator expects the
serialized tile-entry format used by DimCity's YAML saves.
