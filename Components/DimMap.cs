using System.Numerics;
using Raylib_cs;
using static BuildingTypes;

internal class DimMap : DimView
{
    public Vector2 Offset { get; set; } = new(0, 0);
    private int Zoom { get; set; } = Constants.minZoom;

    private Dictionary<Vector2, Tile> tiles;
    private readonly Dictionary<Vector2, (bool Existed, Tile? Tile)> lastChangedTiles = [];
    private Dictionary<Vector2, Color> overlay;
    private BuildingTypes.BuildingType? activeBuildType;
    private Vector2 buildStart;



    internal DimMap(Rect bounds, Console console, DimCity city) : base(bounds, console)
    {
        tiles = city.Tiles;
        overlay = [];
        console.Write($"Map mounted at {bounds}", debug: true);
    }

    internal override void Draw()
    {
        DrawTiles();
        DrawOverlay();
    }

    private void DrawTiles()
    {
        foreach (var tileWithLocation in tiles)
        {
            // get tile bounds
            var tileBounds = new Rect
            {
                position = new Vector2(tileWithLocation.Key.X * Zoom + Offset.X, tileWithLocation.Key.Y * Zoom + Offset.Y),
                size = new Vector2(Zoom, Zoom)
            };

            // check if the tile is within the visible bounds of the map
            if (!Bounds.Intersects(tileBounds)) continue;

            // draw
            tileWithLocation.Value.Draw(tileBounds, activeBuildType);
        }
    }

    private void DrawOverlay()
    {
        foreach (var pixel in overlay)
        {
            // get bounds
            var pixelBounds = new Rect
            {
                position = new Vector2(pixel.Key.X * Zoom + Offset.X, pixel.Key.Y * Zoom + Offset.Y),
                size = new Vector2(Zoom, Zoom)
            };

            // check if the pixel is within the visible bounds of the map
            if (!Bounds.Intersects(pixelBounds)) continue;

            // draw
            DimLib.DrawRect(pixelBounds, pixel.Value);
        }
    }

    public void ZoomIn()
    {
        ZoomIn(Bounds.Center());
    }

    public void ZoomIn(Vector2 anchor)
    {
        SetZoom(Zoom + 1, anchor);
    }

    public void ZoomOut()
    {
        ZoomOut(Bounds.Center());
    }

    public void ZoomOut(Vector2 anchor)
    {
        SetZoom(Zoom - 1, anchor);
    }

    private void SetZoom(int newZoom, Vector2 anchor)
    {
        if (newZoom < Constants.minZoom || newZoom > Constants.maxZoom) return;

        var tileAtAnchor = (anchor - Offset) / Zoom;
        Zoom = newZoom;
        Offset = anchor - tileAtAnchor * Zoom;
    }

    internal void Build(BuildingTypes.BuildingType selectedBuildingType, Vector2 mousePosition)
    {
        var category = BuildingTypes.CategoryForBuildingType(selectedBuildingType);
        if (category == BuildingTypes.BuildingCategory.Terraform)
        {
            var position = MouseToTile(mousePosition);
            SetTerraType(position, selectedBuildingType);

            return;
        }

        if (activeBuildType != selectedBuildingType) return;

        var end = MouseToTile(mousePosition);
        overlay.Clear();

        IEnumerable<Vector2> shape = BuildingTypes.LinearBuildingCategories().Contains(category)
            ? DimLib.LineTiles(buildStart, end)
            : DimLib.RectangleTiles(buildStart, end);

        var color = BuildingTypes.ColorForBuildingType(selectedBuildingType);
        foreach (var position in shape)
        {
            if (!CanBuildAt(selectedBuildingType, position)) continue;
            overlay[position] = color;
        }
    }

    internal void BeginBuild(BuildingTypes.BuildingType selectedBuildingType, Vector2 mousePosition)
    {
        BeginUndoAction();
        overlay.Clear();
        if (BuildingTypes.CategoryForBuildingType(selectedBuildingType) == BuildingTypes.BuildingCategory.Terraform)
        {
            activeBuildType = null;
            return;
        }

        activeBuildType = selectedBuildingType;
        buildStart = MouseToTile(mousePosition);
        Build(selectedBuildingType, mousePosition);
    }

    internal void CommitBuild()
    {
        if (activeBuildType.HasValue)
        {
            foreach (var position in overlay.Keys)
            {
                SetBuildingType(position, activeBuildType.Value);

                // apply power to adjacent tiles if building power
                if (activeBuildType.Value == BuildingType.Power)
                {
                    foreach (var adjacent in DimLib.ManhattenTiles(position, Constants.powerRadius))
                    {
                        if (tiles.TryGetValue(adjacent, out var adjacentTile))
                        {
                            RecordTileBeforeChange(adjacent);
                            adjacentTile.HasPower = true;
                        }
                        else
                        {
                            RecordTileBeforeChange(adjacent);
                            tiles.Add(adjacent, new Tile { HasPower = true });
                        }
                    }
                }
            }
        }

        activeBuildType = null;
        overlay.Clear();
    }

    internal void Bulldoze(Vector2 mousePosition)
    {
        var position = MouseToTile(mousePosition);
        if (tiles.TryGetValue(position, out var tile))
        {
            if (tile.BuildingType == BuildingType.Power)
            {
                // remove power from adjacent tiles if the building is a power plant
                foreach (var adjacent in DimLib.ManhattenTiles(position, Constants.powerRadius))
                {
                    if (tiles.TryGetValue(adjacent, out var adjacentTile))
                    {
                        adjacentTile.HasPower = false;
                    }
                }
            }

            tiles.Remove(position);
        }
    }

    internal void BeginUndoAction()
    {
        lastChangedTiles.Clear();
    }

    internal bool Undo()
    {
        if (lastChangedTiles.Count == 0) return false;

        foreach (var (position, original) in lastChangedTiles)
        {
            if (original.Existed)
            {
                tiles[position] = original.Tile!;
            }
            else
            {
                tiles.Remove(position);
            }
        }

        lastChangedTiles.Clear();
        return true;
    }

    private void SetTerraType(Vector2 position, BuildingType terraType)
    {
        RecordTileBeforeChange(position);
        if (!tiles.TryGetValue(position, out var tile))
        {
            tile = new Tile();
            tiles[position] = tile;
        }

        tile.TerraType = terraType;
    }

    private void SetBuildingType(Vector2 position, BuildingType buildingType)
    {
        RecordTileBeforeChange(position);
        if (!tiles.TryGetValue(position, out var tile))
        {
            tile = new Tile();
            tiles[position] = tile;
        }
        tile.BuildingType = buildingType;
    }

    private bool CanBuildAt(BuildingType buildingType, Vector2 position)
    {
        var hasTile = tiles.TryGetValue(position, out var tile);
        var terraType = hasTile ? tile!.TerraType : BuildingType.Select;

        return buildingType switch
        {
            BuildingType.Power or BuildingType.Rail =>
                terraType is BuildingType.Land or BuildingType.Forest or BuildingType.Mountains,
            BuildingType.Road =>
                terraType is BuildingType.Land or BuildingType.Forest,
            BuildingType.Residential or BuildingType.Commercial or BuildingType.Industrial =>
                terraType == BuildingType.Land
                && hasTile
                && CategoryForBuildingType(tile!.BuildingType) is not (BuildingCategory.Transportation or BuildingCategory.Utilities),
            _ => true
        };
    }

    private void RecordTileBeforeChange(Vector2 position)
    {
        if (lastChangedTiles.ContainsKey(position)) return;

        var existed = tiles.TryGetValue(position, out var tile);
        lastChangedTiles[position] = (existed, existed
            ? new Tile
            {
                BuildingType = tile!.BuildingType,
                TerraType = tile.TerraType,
                HasPower = tile.HasPower
            }
            : null);
    }

    private Vector2 MouseToTile(Vector2 mousePosition)
    {
        var tileX = (int)((mousePosition.X - Offset.X) / Zoom);
        var tileY = (int)((mousePosition.Y - Offset.Y) / Zoom);
        return new Vector2(tileX, tileY);
    }
}
