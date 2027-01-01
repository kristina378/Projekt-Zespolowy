import geopandas as gpd
import pandas as pd

from app.gis.crs import to_metric


def calculate_area(gdf: gpd.GeoDataFrame) -> pd.Series:
    """Calculates area of each shape in m²"""
    data = to_metric(gdf) # Convert first, so the input can be in any CRS
    return data.area


def buffer(gdf: gpd.GeoDataFrame, radius_m: float) -> gpd.GeoDataFrame:
    """Return gdf with each shape enlarged by radius_m metres, in EPSG:2180."""

    if(radius_m <= 0):
        raise ValueError("radius_m must be greater than 0")
    
    data = to_metric(gdf)
    data["geometry"] = data.buffer(radius_m)

    return data


def clip(gdf: gpd.GeoDataFrame, area: gpd.GeoDataFrame) -> gpd.GeoDataFrame:
    """Return the parts of gdf that lie inside area, in EPSG:2180."""

    gdf_m = to_metric(gdf)
    area_m = to_metric(area)

    return gpd.clip(gdf_m, area_m)