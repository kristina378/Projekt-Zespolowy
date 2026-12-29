import geopandas as gpd
import pytest
from shapely.geometry import box

from app.gis.crs import to_wgs84
from app.gis.operations import calculate_area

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