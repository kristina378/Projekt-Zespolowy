# Bank Danych o Lasach (BDL) Integration

## Overview

The BDL module provides access to spatial forest data through the Bank Danych o Lasach OGC API.

- API URL: https://ogcapi.bdl.lasy.gov.pl
- Module: `app/sources/bdl.py`
- HTTP client: `httpx`
- Data format: JSON / GeoJSON
- Default collection: `RDLP_Torun_wydzielenia`
- Request timeout: 30 seconds

## Features

- Retrieving available collections.
- Retrieving collection metadata.
- Retrieving individual spatial features.
- Spatial filtering using bounding boxes (BBOX).
- Manual and automatic pagination.
- Input parameter validation.
- Basic JSON and GeoJSON response validation.
- HTTP, connection and timeout error handling.

## Available functions

| Function | Description |
|---|---|
| `get_collections()` | Returns available BDL collections. |
| `get_collection(collection_id)` | Returns collection metadata. |
| `get_features(collection_id, bbox, limit, offset)` | Returns a page of spatial features. |
| `get_feature(collection_id, feature_id)` | Returns an individual spatial feature. |
| `get_all_features(collection_id, bbox, page_size, max_pages)` | Retrieves multiple pages of spatial features. |

## Usage examples

### Retrieve available collections

```python
from app.sources.bdl import get_collections

data = get_collections()

for collection in data["collections"]:
    print(collection["id"])
```

### Retrieve forest features within a bounding box

```python
from app.sources.bdl import get_features

data = get_features(
    collection_id="RDLP_Torun_wydzielenia",
    bbox=(18.50, 52.95, 18.75, 53.10),
    limit=5,
)

print(data["features"])
```

BBOX coordinates are provided in the following order:

```text
(min_lon, min_lat, max_lon, max_lat)
```

Coordinates are expressed in geographic degrees.

### Retrieve multiple pages

```python
from app.sources.bdl import get_all_features

data = get_all_features(
    bbox=(18.50, 52.95, 18.75, 53.10),
    page_size=100,
    max_pages=5,
)

print(data["numberMatched"])
print(data["numberReturned"])
print(data["hasMore"])
```

The `hasMore` field indicates whether the API advertised another page of results.

The `max_pages` parameter limits the number of requests and prevents uncontrolled data retrieval.

## Error handling

API-related errors are represented by `BDLAPIError`.

```python
from app.sources.bdl import get_collection, BDLAPIError

try:
    data = get_collection("RDLP_Torun_wydzielenia")
except BDLAPIError as exc:
    print(f"BDL error: {exc}")
```

Invalid input parameters, such as incorrect bounding box coordinates or negative offsets, raise `ValueError`.

## Running tests

Run the following command from the project root:

```bash
python -m unittest discover -s tests -p "test_bdl.py" -v
```

The module includes 21 unit tests covering:

- Data retrieval.
- Request parameters.
- Input validation.
- Pagination.
- HTTP errors.
- Connection errors.
- Request timeouts.
- Invalid JSON and GeoJSON responses.

Unit tests use mocked API responses and do not require an internet connection.

## Limitations

- Data availability depends on the external BDL API.
- Automatic pagination is limited by the `max_pages` parameter.
- GeoJSON validation covers the basic response structure, not individual geometries.
- Bounding boxes crossing the antimeridian are not supported.
- The module currently returns data directly without database storage or caching.
- Integration with the application's REST API and GIS processing layer is outside the current module scope.