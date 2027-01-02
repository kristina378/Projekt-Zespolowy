import pytest
from shapely.geometry import box, mapping

from app.services.objects import find_objects

TORUN = {"lat": 53.0138, "lon": 18.5984}


def make_forest(species: str | None, min_lon: float, min_lat: float) -> dict:
    """One piece of forest in the same format as BDL, about 700 x 1100 m."""
    shape = box(min_lon, min_lat, min_lon + 0.01, min_lat + 0.01)
    return {
        "type": "Feature",
        "properties": {"species_cd": species, "nazwa": "BDL_12_24_TORUN_2026"},
        "geometry": mapping(shape),
    }


@pytest.fixture
def bdl_forests(monkeypatch) -> list[dict]:
    """Replace the real BDL request. Tests add the forests they need to this list."""
    forests = []
    monkeypatch.setattr(
        "app.services.objects.get_all_features",
        lambda **kwargs: {"features": forests},
    )
    return forests


def get_names(result: dict) -> list[str]:
    return sorted(feature["properties"]["name"] for feature in result["features"])


def test_keeps_only_objects_within_radius() -> None:
    result = find_objects(["rezerwaty"], **TORUN, radius_m=5000)

    # Las Piwnicki is about 9 km from the centre of Toruń
    assert get_names(result) == ["Rezerwat Kępa Bazarowa"]


def test_joins_layers(bdl_forests) -> None:
    bdl_forests.append(make_forest("SO", 18.60, 53.01))

    result = find_objects(["lasy", "parki"], **TORUN, radius_m=5000)

    layers = {feature["properties"]["layer"] for feature in result["features"]}
    assert layers == {"lasy", "parki"}


def test_forests_of_one_species_are_merged(bdl_forests) -> None:
    bdl_forests.append(make_forest("SO", 18.58, 53.01))
    bdl_forests.append(make_forest("SO", 18.61, 53.01))
    bdl_forests.append(make_forest("BRZ", 18.60, 53.00))

    result = find_objects(["lasy"], **TORUN, radius_m=5000)

    assert get_names(result) == ["Las brzozowy", "Las sosnowy"]


def test_pieces_without_trees_are_skipped(bdl_forests) -> None:
    bdl_forests.append(make_forest(None, 18.60, 53.01))

    result = find_objects(["lasy"], **TORUN, radius_m=5000)

    assert result["features"] == []


def test_unknown_species_gets_general_name(bdl_forests) -> None:
    bdl_forests.append(make_forest("XYZ", 18.60, 53.01))

    result = find_objects(["lasy"], **TORUN, radius_m=5000)

    assert get_names(result) == ["Las"]


def test_nothing_found(bdl_forests) -> None:
    result = find_objects(["lasy"], **TORUN, radius_m=5000)

    assert result["type"] == "FeatureCollection"
    assert result["features"] == []


def test_unknown_layer() -> None:
    with pytest.raises(ValueError, match="Unknown layer: jeziora"):
        find_objects(["jeziora"], **TORUN, radius_m=5000)