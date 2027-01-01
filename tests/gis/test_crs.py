import json
from pathlib import Path

import geopandas as gpd
from shapely.geometry import Point


import pytest

from app.gis.crs import(
    to_metric,
    to_wgs84
)

data = Path(__file__).parent.parent  / "fixtures" / "gis" / "conversion.json"
CITIES = json.loads(data.read_text(encoding="utf-8"))

@pytest.mark.parametrize("city", CITIES, ids=lambda c: c["name"])
def test_to_metric(city) -> None:

    gdf = gpd.GeoDataFrame({"name": [city["name"]]}, geometry=[Point(city["lon"],city["lat"])], crs="EPSG:4326")

    point = to_metric(gdf)["geometry"][0]

    assert point.x ==  pytest.approx(city["x"], abs = 1)
    assert point.y ==  pytest.approx(city["y"], abs = 1)


@pytest.mark.parametrize("city", CITIES, ids=lambda c: c["name"])
def test_to_wgs84(city) -> None:
    gdf = gpd.GeoDataFrame({"name": [city["name"]]}, geometry=[Point(city["lon"],city["lat"])], crs="EPSG:4326")

    coordinates = to_wgs84(to_metric(gdf))["geometry"][0]

    assert coordinates.x ==  pytest.approx(city["lon"], abs=1e-6)
    assert coordinates.y==  pytest.approx(city["lat"], abs=1e-6)


def test_missing_crs_raises() -> None:
    gdf = gpd.GeoDataFrame({"name": ["Warsaw"]}, geometry=[Point(1, 2)])

    with pytest.raises(ValueError, match="no CRS"):
        to_metric(gdf)
