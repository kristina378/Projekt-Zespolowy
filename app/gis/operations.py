import geopandas as gpd
import pandas as pd

from app.gis.crs import to_metric


def calculate_area(gdf: gpd.GeoDataFrame) -> pd.Series:
    """Calculates area of each shape in m²"""
    data = to_metric(gdf) # Convert first, so the input can be in any CRS
    return data.area
