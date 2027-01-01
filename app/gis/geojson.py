import geopandas as gpd
from json import loads

from app.gis.crs import to_wgs84

def to_geojson(gdf: gpd.GeoDataFrame) -> dict:
    """Return gdf as a GeoJSON dict, always in EPSG:4326."""
    result = loads(to_wgs84(gdf).to_json())
    return result