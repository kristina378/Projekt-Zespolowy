# Data contract

### 1. Which system do we use for storing and sending data, and which for measuring?

- **EPSG:4326** for storing and sending data (unit: degrees)
- **EPSG:2180** for measuring (unit: metres)

### 2. In what order do we write coordinates?

In **EPSG:4326** (GeoJSON and `Point(...)`):
- first **lon** (*longitude*)
- second **lat** (*latitude*)

In **EPSG:2180**:
- first **x** coordinate (*east*)
- second **y** coordinate (*north*)

*Always check the order in data from other sources, because it can be swapped.*

**Watch out:** our own functions take **`lat` first**, for example `wyszukaj_obiekty(warstwa, lat, lon, promien_km)`. Mixing up the order gives no error, only a wrong place.

***Pass them by name, `f(lat=53.01, lon=18.60)`, so the order doesn't matter.***

### 3. What does a GeoJSON (ready format for the map) response look like?

Example:
```json
{
  "type": "FeatureCollection",
  "features": [
    {
      "id": "0",
      "type": "Feature",
      "properties": { "name": "Toruń" },
      "geometry": { "type": "Point", "coordinates": [18.5984, 53.0138] }
    }
  ]
}
```

### 4. What happens when data **has no CRS**?

`to_metric`, `to_wgs84` and `to_geojson` raise a **ValueError** if the table has no CRS (`gdf.crs is None`).

If you know which system the data uses, set it first: `gdf = gdf.set_crs("EPSG:4326")`.
Don't guess: a wrong CRS gives wrong places without an error.

### 5. Which function do I use?

If you want coordinates in metres (**EPSG:2180**, for example to calculate a distance):
- use `to_metric` from `app/gis/crs.py`

If you want coordinates back in degrees (**EPSG:4326**):
- use `to_wgs84` from `app/gis/crs.py`

If you want the ***ready format for the map***:
- use `to_geojson` from `app/gis/geojson.py`