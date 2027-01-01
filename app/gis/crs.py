import geopandas as gpd

METRIC_CRS = "EPSG:2180"
WGS84 = "EPSG:4326"


def _require_crs(gdf: gpd.GeoDataFrame) -> None:
    """Raise ValueError if gdf has no CRS."""
    if(gdf.crs is None):
        raise ValueError("GeoDataFrame has no CRS, set it before converting")


def to_metric(gdf: gpd.GeoDataFrame) -> gpd.GeoDataFrame:
    """Return gdf converted to EPSG:2180 (metres)."""
    _require_crs(gdf)
    return gdf.to_crs(METRIC_CRS)

def to_wgs84(gdf: gpd.GeoDataFrame) -> gpd.GeoDataFrame:
    """Return gdf converted to EPSG:4326 (degrees)."""
    _require_crs(gdf)
    return gdf.to_crs(WGS84)

