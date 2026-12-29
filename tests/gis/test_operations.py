from math import pi

import geopandas as gpd
import pytest
from shapely.geometry import Point, box

from app.gis.crs import to_metric, to_wgs84
from app.gis.operations import buffer, calculate_area, clip

# Both shapes are near Toruń, in EPSG:2180 (metres)
SQUARE = box(473000, 572000, 473100, 572100)  # 100 x 100 m
RECTANGLE = box(473000, 572000, 473200, 572100)  # 200 x 100 m


def test_calculate_area() -> None:
    gdf = gpd.GeoDataFrame({"name": ["square"]}, geometry=[SQUARE], crs="EPSG:2180")

    area = calculate_area(gdf)

    assert area[0] == pytest.approx(10_000, abs=1)


def test_calculate_area_from_degrees() -> None:
    gdf = gpd.GeoDataFrame({"name": ["square"]}, geometry=[SQUARE], crs="EPSG:2180")

    area = calculate_area(to_wgs84(gdf))

    assert area[0] == pytest.approx(10_000, abs=1)


def test_calculate_area_many_shapes() -> None:
    gdf = gpd.GeoDataFrame(
        {"name": ["square", "rectangle"]},
        geometry=[SQUARE, RECTANGLE],
        crs="EPSG:2180",
    )

    area = calculate_area(gdf)

    assert area.tolist() == pytest.approx([10_000, 20_000], abs=1)


def test_calculate_area_missing_crs() -> None:
    gdf = gpd.GeoDataFrame({"name": ["square"]}, geometry=[SQUARE])

    with pytest.raises(ValueError, match="no CRS"):
        calculate_area(gdf)


RADIUS = 10.0 # radius in meters

@pytest.fixture
def torun() -> gpd.GeoDataFrame:
    return gpd.GeoDataFrame({"name": ["Toruń"]}, geometry=[Point(18.5984, 53.0138)], crs="EPSG:4326")


def test_buffer_from_degrees(torun) -> None:

    data = buffer(torun, RADIUS)

    center = data["geometry"][0].centroid
    expected = to_metric(torun)["geometry"][0]

    #checks if `buffer` outlined right area
    assert calculate_area(data)[0] == pytest.approx(pi * RADIUS**2, rel=0.01)


    assert len(data["geometry"]) == 1
    assert center.x == pytest.approx(expected.x, abs = 1)
    assert center.y == pytest.approx(expected.y, abs = 1)
    


def test_buffer_keeps_columns(torun) -> None:

    data = buffer(torun, RADIUS)
    assert data["name"][0] == "Toruń"


@pytest.mark.parametrize("radius", [0, -100])
def test_buffer_wrong_radius(torun,radius) -> None:
    with pytest.raises(ValueError, match = "greater than 0"):
        buffer(torun, radius)


HALF = box(473050, 572000, 473200, 572100)

def test_clip() -> None:

    gdf = gpd.GeoDataFrame({"name": ["square"]}, geometry=[SQUARE], crs="EPSG:2180")
    area = gpd.GeoDataFrame({"name": ["half"]}, geometry=[HALF], crs="EPSG:2180")

    clipped = clip(gdf, area)

    assert clipped.area[0] == pytest.approx(5_000, abs = 1)

def test_clip_mixed_crs() -> None:
    gdf = gpd.GeoDataFrame({"name": ["square"]}, geometry=[SQUARE], crs="EPSG:2180")
    area = gpd.GeoDataFrame({"name": ["half"]}, geometry=[HALF], crs="EPSG:2180")

    area_d = to_wgs84(area)

    clipped = clip(gdf, area_d)
    assert clipped.area[0] == pytest.approx(5_000, abs = 1)

def test_clip_outside() -> None:
    gdf = gpd.GeoDataFrame({"name": ["square"]}, geometry=[SQUARE], crs="EPSG:2180")

    far_away_area = gpd.GeoDataFrame({"name": ["far"]}, geometry=[box(480000, 572000, 480100, 572100)], crs="EPSG:2180")

    clipped = clip(gdf, far_away_area)
    assert len(clipped) == 0
