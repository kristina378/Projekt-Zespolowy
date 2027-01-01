import geopandas as gpd
import pandas as pd
from shapely import Point

from app.gis.crs import WGS84
from app.gis.geojson import to_geojson
from app.gis.operations import buffer, clip


# Temporary data near Toruń: (name, lat, lon), approximate coordinates.
# Will be replaced with real sources (BDL, OpenStreetMap, GDOŚ).
SAMPLE_OBJECTS = {
    "lasy": [
        ("Uroczysko Barbarka", 53.0480, 18.5450),
        ("Las Bielański", 53.0270, 18.5620),
    ],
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

def _load_layer(layer: str) -> gpd.GeoDataFrame:
    """Return all objects of one layer, with name and layer."""

    if (layer not in SAMPLE_OBJECTS):
        raise ValueError(f"Unknown layer: {layer}")

    names = []
    points = []

    for name, lat, lon in SAMPLE_OBJECTS[layer]:
        names.append(name)
        points.append(Point(lon,lat))

    return gpd.GeoDataFrame({"name": names, "layer": layer}, geometry = points, crs = "EPSG:4326")


def find_objects(layers: list[str], lat: float, lon: float, radius_m: float) -> dict:
    """Return objects from the given layers within radius_m metres, as GeoJSON."""

    tables = [_load_layer(layer) for layer in layers]
    objects = pd.concat(tables, ignore_index=True)

    center = gpd.GeoDataFrame(geometry=[Point(lon, lat)], crs=WGS84)
    circle = buffer(center, radius_m)

    return to_geojson(clip(objects, circle))

