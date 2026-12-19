import unittest
from unittest.mock import patch

import httpx

from app.sources.bdl import (
    BDLAPIError,
    get_collections,
    get_collection,
    get_features,
    get_feature,
    get_all_features,
)


class TestBDL(unittest.TestCase):

    @patch("app.sources.bdl.httpx.get")
    def test_get_collections(self, mock_get):
        mock_get.return_value.json.return_value = {
            "collections": [
                {"id": "rdlp"},
                {"id": "nadlesnictwa"},
            ]
        }

        data = get_collections()

        self.assertEqual(len(data["collections"]), 2)

    @patch("app.sources.bdl.httpx.get")
    def test_get_collection(self, mock_get):
        mock_get.return_value.json.return_value = {
            "id": "rdlp",
            "title": "RDLP",
        }

        data = get_collection("rdlp")
        self.assertEqual(data["id"], "rdlp")

    @patch("app.sources.bdl.httpx.get")
    def test_get_features(self, mock_get):
        mock_get.return_value.json.return_value = {
            "type": "FeatureCollection",
            "numberMatched": 1,
            "numberReturned": 1,
            "features": [{"id": 1}],
        }

        data = get_features(limit=1)

        self.assertEqual(data["numberReturned"], 1)
        self.assertEqual(data["features"][0]["id"], 1)

    @patch("app.sources.bdl.httpx.get")
    def test_get_feature(self, mock_get):
        mock_get.return_value.json.return_value = {
            "type": "Feature",
            "id": 1,
        }

        data = get_feature("rdlp", 1)

        self.assertEqual(data["id"], 1)

    @patch("app.sources.bdl.httpx.get")
    def test_bbox_parameters(self, mock_get):
        mock_get.return_value.json.return_value = {
            "type": "FeatureCollection",
            "features": [],
        }

        get_features(
            bbox=(18.50, 52.95, 18.75, 53.10),
            limit=5,
            offset=10,
        )

        params = mock_get.call_args.kwargs["params"]

        self.assertEqual(
            params["bbox"],
            "18.5,52.95,18.75,53.1",
        )
        self.assertEqual(params["limit"], 5)
        self.assertEqual(params["offset"], 10)

    def test_invalid_bbox(self):
        with self.assertRaises(ValueError):
            get_features(
                bbox=(18.75, 53.10, 18.50, 52.95)
            )

    def test_invalid_latitude(self):
        with self.assertRaises(ValueError):
            get_features(
                bbox=(18.50, 95, 18.75, 100)
            )

    def test_invalid_bbox_length(self):
        with self.assertRaises(ValueError):
            get_features(bbox=(18.50, 52.95, 18.75))

    def test_invalid_limit(self):
        with self.assertRaises(ValueError):
            get_features(limit=0)

    def test_invalid_offset(self):
        with self.assertRaises(ValueError):
            get_features(offset=-1)

    def test_invalid_page_size(self):
        with self.assertRaises(ValueError):
            get_all_features(page_size=0)

    def test_invalid_max_pages(self):
        with self.assertRaises(ValueError):
            get_all_features(max_pages=0)

    @patch("app.sources.bdl.httpx.get")
    def test_timeout(self, mock_get):
        mock_get.side_effect = httpx.ReadTimeout(
            "Request timed out"
        )

        with self.assertRaises(BDLAPIError):
            get_collections()

    @patch("app.sources.bdl.httpx.get")
    def test_connection_error(self, mock_get):
        mock_get.side_effect = httpx.ConnectError(
            "Connection failed"
        )

        with self.assertRaises(BDLAPIError):
            get_collections()

    @patch("app.sources.bdl.httpx.get")
    def test_http_error(self, mock_get):
        request = httpx.Request(
            "GET",
            "https://ogcapi.bdl.lasy.gov.pl/collections",
        )

        response = httpx.Response(
            404,
            request=request,
        )

        mock_get.return_value = response

        with self.assertRaisesRegex(BDLAPIError, "404"):
            get_collections()

    @patch("app.sources.bdl.httpx.get")
    def test_invalid_json(self, mock_get):
        mock_get.return_value.json.side_effect = ValueError(
            "Invalid JSON"
        )

        with self.assertRaises(BDLAPIError):
            get_collections()

    @patch("app.sources.bdl.httpx.get")
    def test_invalid_json_structure(self, mock_get):
        mock_get.return_value.json.return_value = []

        with self.assertRaises(BDLAPIError):
            get_collections()

    @patch("app.sources.bdl.httpx.get")
    def test_invalid_geojson(self, mock_get):
        mock_get.return_value.json.return_value = {
            "type": "InvalidType",
            "features": [],
        }

        with self.assertRaises(BDLAPIError):
            get_features()

    @patch("app.sources.bdl.httpx.get")
    def test_invalid_features_list(self, mock_get):
        mock_get.return_value.json.return_value = {
            "type": "FeatureCollection",
            "features": None,
        }

        with self.assertRaises(BDLAPIError):
            get_features()

    @patch("app.sources.bdl.get_features")
    def test_pagination(self, mock_get_features):
        mock_get_features.side_effect = [
            {
                "numberMatched": 3,
                "features": [{"id": 1}, {"id": 2}],
                "links": [{"rel": "next"}],
            },
            {
                "numberMatched": 3,
                "features": [{"id": 3}],
                "links": [],
            },
        ]

        data = get_all_features(
            page_size=2,
            max_pages=5,
        )

        self.assertEqual(data["numberReturned"], 3)
        self.assertFalse(data["hasMore"])
        self.assertEqual(mock_get_features.call_count, 2)

        offsets = [
            call.kwargs["offset"]
            for call in mock_get_features.call_args_list
        ]

        self.assertEqual(offsets, [0, 2])

    @patch("app.sources.bdl.get_features")
    def test_pagination_max_pages(self, mock_get_features):
        mock_get_features.return_value = {
            "numberMatched": 100,
            "features": [{"id": 1}],
            "links": [{"rel": "next"}],
        }

        data = get_all_features(
            page_size=1,
            max_pages=1,
        )

        self.assertEqual(data["numberReturned"], 1)
        self.assertTrue(data["hasMore"])
        self.assertEqual(mock_get_features.call_count, 1)


if __name__ == "__main__":
    unittest.main()