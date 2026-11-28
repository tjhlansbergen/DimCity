using Raylib_cs;
using static BuildingTypes;

public class Tile
{
    // keep public for serialization
    public BuildingType BuildingType { get; set; }

    public BuildingType TerraType { get; set; }

    public bool HasPower { get; set; }

    internal void Draw(Rect bounds, BuildingType? activeBuildType)
    {
        var terraType = TerraType;
        var buildingType = BuildingType;

        if (CategoryForBuildingType(buildingType) == BuildingCategory.Zoning)
        {
            var background = terraType == BuildingType.Select
                ? ColorForBuildingType(BuildingType.Land)
                : ColorForBuildingType(terraType);
            DimLib.DrawRect(bounds, background);
            Raylib.DrawPixelV(bounds.Center(), ColorForBuildingType(buildingType));
            return;
        }

        if (terraType != BuildingType.Select)
        {
            DimLib.DrawRect(bounds, ColorForBuildingType(terraType));
        }

        if (buildingType == BuildingType.Power)
        {
            if (bounds.size.X > 5) bounds = bounds.Shrink(1);
            DimLib.DrawCircle(bounds, ColorForBuildingType(buildingType));

            // 'preview' 
            if (activeBuildType == BuildingType.Power)
            {
                DimLib.DrawCircleWithOutline(bounds.Grow((int)(bounds.size.X * Constants.powerRadius)), Colors.Background, ColorForBuildingType(buildingType));
            }
            return;
        }

        if (CategoryForBuildingType(buildingType) == BuildingCategory.Transportation)
        {
            DimLib.DrawRect(bounds.Shrink(1), ColorForBuildingType(buildingType));
            return;
        }

        if (CategoryForBuildingType(buildingType) != BuildingCategory.None)
        {
            DimLib.DrawRect(bounds, ColorForBuildingType(buildingType));
        }
        
    }
}