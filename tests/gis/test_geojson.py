import pytest

import geopandas as gpd
from shapely.geometry import Point

from app.gis.geojson import to_geojson
from app.gis.crs import to_metric

def test_to_geojson()-> None:

    gdf = gpd.GeoDataFrame({"name": ["Toruń"]}, geometry=[Point(18.5984, 53.0138)], crs="EPSG:4326")
    result = to_geojson(to_metric(gdf))

    feature = result["features"][0]

    assert result["type"] == "FeatureCollection"
    assert feature["properties"]["name"] == "Toruń"
    assert feature["geometry"]["coordinates"] == pytest.approx([18.5984, 53.0138], abs=1e-6)
