import geopandas as gpd
import pandas as pd
from shapely import Point

from app.gis.crs import WGS84, to_wgs84
from app.gis.geojson import to_geojson
from app.gis.operations import buffer, clip
from app.sources.bdl import get_all_features

# Temporary data near Toruń: (name, lat, lon), approximate coordinates.
# Will be replaced with real sources (BDL, OpenStreetMap, GDOŚ).
SAMPLE_OBJECTS = {
    "parki": [
        ("Park Miejski na Bydgoskim Przedmieściu", 53.0180, 18.5830),
        ("Park Glazja", 53.0130, 18.6120),
        ("Park Tysiąclecia", 53.0200, 18.6280),
    ],
    "rezerwaty": [
        ("Rezerwat Kępa Bazarowa", 53.0060, 18.6160),
        ("Rezerwat Las Piwnicki", 53.0950, 18.5600),
    ],
}

FOREST_NAMES = {
    "SO": "Las sosnowy",
    "BRZ": "Las brzozowy",
    "AK": "Las robiniowy",
    "DB": "Las dębowy",
}

def _load_layer(layer: str, area: gpd.GeoDataFrame) -> gpd.GeoDataFrame:
    """Return the objects of one layer, with columns name, layer and geometry.

    Forests come from BDL, other layers still use SAMPLE_OBJECTS.
    Raises ValueError if the layer is unknown.
    """

    if(layer == "lasy"):
        return _load_forests(area)

    if (layer not in SAMPLE_OBJECTS):
        raise ValueError(f"Unknown layer: {layer}")

    names = []
    points = []

    for name, lat, lon in SAMPLE_OBJECTS[layer]:
        names.append(name)
        points.append(Point(lon,lat))

    return gpd.GeoDataFrame({"name": names, "layer": layer}, geometry = points, crs = "EPSG:4326")

def _load_forests(area) -> gpd.GeoDataFrame:
    """Return real forests from BDL around area, one row per forest type.

    BDL divides forests into many small pieces, so pieces with the same name are merged.
    Pieces without trees (e.g. fire breaks) are skipped.
    Only covers the Toruń region (RDLP Toruń) for now.
    """

    bbox = tuple(to_wgs84(area).total_bounds)
    data = get_all_features(bbox = bbox, page_size = 1000)

    if(len(data["features"]) <= 0):
        return gpd.GeoDataFrame({"name": [], "layer": []}, geometry = [], crs = WGS84)

    gdf = gpd.GeoDataFrame.from_features(data["features"], crs=WGS84)
    gdf = gdf[gdf["species_cd"].notna()].copy()

    gdf["name"] = gdf["species_cd"].map(FOREST_NAMES).fillna("Las")
    gdf["layer"] = "lasy"
    gdf = gdf[["name", "layer", "geometry"]]

    return gdf.dissolve(by = "name", as_index = False)


def find_objects(layers: list[str], lat: float, lon: float, radius_m: float) -> dict:
    """Return objects from the given layers within radius_m metres, as GeoJSON.

    Each object has name and layer in its properties, see docs/gis/data-contract.md.
    Shapes are cut at the edge of the circle.
    """

    center = gpd.GeoDataFrame(geometry=[Point(lon, lat)], crs=WGS84)
    circle = buffer(center, radius_m)

    tables = [_load_layer(layer, circle) for layer in layers]
    objects = pd.concat(tables, ignore_index=True)

    return to_geojson(clip(objects, circle))

