# Data contract

### 1. Which system do we use for storing and sending data, and which for measuring?

- **EPSG:4326** for storing and sending data (unit: degrees)
- **EPSG:2180** for measuring (unit: metres)

**Distances:** GIS functions take **metres** (`radius_m`), agent tools take **kilometres** (`promien_km`). Multiply by 1000 when you pass a distance from an agent tool to a GIS function.

### 2. In what order do we write coordinates?

In **EPSG:4326** (GeoJSON and `Point(...)`):
- first **lon** (*longitude*)
- second **lat** (*latitude*)

In **EPSG:2180**:
- first **x** coordinate (*east*)
- second **y** coordinate (*north*)

*Always check the order in data from other sources, because it can be swapped.*

**Watch out:** our own functions take **`lat` first**, for example `wyszukaj_obiekty(warstwy, lat, lon, promien_km)`. Mixing up the order gives no error, only a wrong place.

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
      "properties": { "name": "Las Bielański", "layer": "lasy" },
      "geometry": { "type": "Point", "coordinates": [18.5620, 53.0270] }
    }
  ]
}
```

Every object on the map has these `properties`:
- `name`: the name to show on the map
- `layer`: the layer it belongs to, for example `lasy` or `parki`

***Field names are in English. The values can be in Polish.***

Sources use their own field names. Convert them to ours before calling `to_geojson`.
For example, `nazwa` in BDL data is the name of the dataset, not of the forest.


### 4. What happens when data **has no CRS**?

All GIS functions raise a **ValueError** if the table has no CRS (`gdf.crs is None`).

If you know which system the data uses, set it first: `gdf = gdf.set_crs("EPSG:4326")`.
Don't guess: a wrong CRS gives wrong places without an error.

### 5. Which function do I use?

| I want to... | Function | File |
|---|---|---|
| get coordinates in metres (**EPSG:2180**) | `to_metric` | `app/gis/crs.py` |
| get coordinates in degrees (**EPSG:4326**) | `to_wgs84` | `app/gis/crs.py` |
| get the ***ready format for the map*** | `to_geojson` | `app/gis/geojson.py` |
| calculate the area of each shape in m² | `calculate_area` | `app/gis/operations.py` |
| enlarge shapes by a radius in metres | `buffer` | `app/gis/operations.py` |
| cut a layer to an area | `clip` | `app/gis/operations.py` |

These functions accept data in any CRS. `buffer` and `clip` return **EPSG:2180**, so call `to_geojson` at the end to show the result on the map.