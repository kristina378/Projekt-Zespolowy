import httpx
from urllib.parse import quote

BASE_URL = "https://ogcapi.bdl.lasy.gov.pl"
DEFAULT_COLLECTION = "RDLP_Torun_wydzielenia"
TIMEOUT = 30.0

class BDLAPIError(Exception):
    """Raised when a BDL API request fails."""

    pass


def _get_json(endpoint: str, params: dict | None = None) -> dict:
    """Send a GET request to the BDL API."""

    query_params = {"f": "json"}

    if params:
        query_params.update(params)

    try:
        response = httpx.get(
            f"{BASE_URL}{endpoint}",
            params=query_params,
            timeout=TIMEOUT,
        )

        response.raise_for_status()

        data = response.json()

        if not isinstance(data, dict):
            raise BDLAPIError(
                "BDL API returned an unexpected JSON structure."
            )

        return data
    except httpx.TimeoutException as exc:
        raise BDLAPIError(
            "BDL API request timed out."
        ) from exc

    except httpx.HTTPStatusError as exc:
        raise BDLAPIError(
            f"BDL API returned HTTP {exc.response.status_code}."
        ) from exc

    except httpx.RequestError as exc:
        raise BDLAPIError(
            f"Could not connect to BDL API: {exc}"
        ) from exc

    except ValueError as exc:
        raise BDLAPIError(
            "BDL API returned invalid JSON."
        ) from exc


def get_collections() -> dict:
    """Return all available BDL collections."""

    return _get_json("/collections")


def get_collection(collection_id: str) -> dict:
    """Return metadata for a selected collection."""

    collection_id = quote(collection_id, safe="")

    return _get_json(f"/collections/{collection_id}")


def get_features(
    collection_id: str = DEFAULT_COLLECTION,
    bbox: tuple[float, float, float, float] | None = None,
    limit: int = 100,
    offset: int = 0,
) -> dict:
    """Return spatial features from a BDL collection."""

    if limit <= 0:
        raise ValueError("Limit must be greater than zero.")

    if offset < 0:
        raise ValueError("Offset cannot be negative.")

    params = {
        "limit": limit,
        "offset": offset,
    }

    if bbox is not None:
        _validate_bbox(bbox)
        params["bbox"] = ",".join(map(str, bbox))

    collection_id = quote(collection_id, safe="")

    data = _get_json(
        f"/collections/{collection_id}/items",
        params,
    )

    if data.get("type") != "FeatureCollection":
        raise BDLAPIError(
            "Expected a GeoJSON FeatureCollection."
        )

    if not isinstance(data.get("features"), list):
        raise BDLAPIError(
            "BDL API returned an invalid features list."
        )

    return data


def _validate_bbox(
    bbox: tuple[float, float, float, float]
) -> None:
    """Validate bounding box coordinates."""

    if len(bbox) != 4:
        raise ValueError("BBOX must contain four coordinates.")

    min_lon, min_lat, max_lon, max_lat = bbox

    if not (-180 <= min_lon < max_lon <= 180):
        raise ValueError("Invalid BBOX longitude coordinates.")

    if not (-90 <= min_lat < max_lat <= 90):
        raise ValueError("Invalid BBOX latitude coordinates.")


def get_feature(
    collection_id: str,
    feature_id: str | int
) -> dict:
    """Return a single spatial feature."""

    collection_id = quote(collection_id, safe="")
    feature_id = quote(str(feature_id), safe="")

    return _get_json(
        f"/collections/{collection_id}/items/{feature_id}"
    )




def get_all_features(
    collection_id: str = DEFAULT_COLLECTION,
    bbox: tuple[float, float, float, float] | None = None,
    page_size: int = 100,
    max_pages: int = 10,
) -> dict:
    """Retrieve multiple pages of spatial features."""

    if page_size <= 0:
        raise ValueError("Page size must be greater than zero.")

    if max_pages <= 0:
        raise ValueError("Max pages must be greater than zero.")

    features = []
    offset = 0
    number_matched = None
    has_more = False

    for _ in range(max_pages):
        data = get_features(
            collection_id=collection_id,
            bbox=bbox,
            limit=page_size,
            offset=offset,
        )

        page_features = data["features"]
        number_matched = data.get("numberMatched")

        features.extend(page_features)

        offset += len(page_features)

        has_more = any(
            link.get("rel") == "next"
            for link in data.get("links", [])
        )

        if not page_features or not has_more:
            break

    return {
        "type": "FeatureCollection",
        "numberMatched": number_matched,
        "numberReturned": len(features),
        "hasMore": has_more,
        "features": features,
    }