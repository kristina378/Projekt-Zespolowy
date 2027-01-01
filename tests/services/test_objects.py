import pytest

from app.services.objects import find_objects

TORUN = {"lat": 53.0138, "lon": 18.5984}
GDANSK = {"lat": 54.3520, "lon": 18.6466}


def get_names(result: dict) -> set[str]:
    return {feature["properties"]["name"] for feature in result["features"]}


def test_find_objects_keeps_only_objects_within_radius() -> None:
    result = find_objects(["rezerwaty"], **TORUN, radius_m=5000)

    # Las Piwnicki is about 9 km from the centre of Toruń
    assert get_names(result) == {"Rezerwat Kępa Bazarowa"}


def test_find_objects_joins_layers() -> None:
    result = find_objects(["lasy", "parki"], **TORUN, radius_m=10_000)

    layers = {feature["properties"]["layer"] for feature in result["features"]}
    assert layers == {"lasy", "parki"}
    assert len(result["features"]) == 5


def test_find_objects_returns_lon_lat_in_degrees() -> None:
    result = find_objects(["lasy"], **TORUN, radius_m=3000)

    assert get_names(result) == {"Las Bielański"}
    coordinates = result["features"][0]["geometry"]["coordinates"]
    assert coordinates == pytest.approx([18.5620, 53.0270], abs=1e-6)


def test_find_objects_nothing_found() -> None:
    result = find_objects(["lasy"], **GDANSK, radius_m=5000)

    assert result["type"] == "FeatureCollection"
    assert result["features"] == []


def test_find_objects_unknown_layer() -> None:
    with pytest.raises(ValueError, match="Unknown layer: jeziora"):
        find_objects(["jeziora"], **TORUN, radius_m=5000)