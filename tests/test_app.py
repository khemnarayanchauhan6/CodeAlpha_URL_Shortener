import json
import re
import sqlite3
import tempfile
import unittest
from contextlib import closing
from pathlib import Path

from app import create_app


class UrlShortenerTests(unittest.TestCase):
    def setUp(self):
        self.temporary_directory = tempfile.TemporaryDirectory()
        database_path = Path(self.temporary_directory.name) / "test_urls.db"
        self.app = create_app(database_path)
        self.app.config["TESTING"] = True
        self.client = self.app.test_client()

    def tearDown(self):
        self.temporary_directory.cleanup()

    def shorten(self, url):
        return self.client.post(
            "/api/shorten",
            data=json.dumps({"url": url}),
            content_type="application/json",
        )

    def test_valid_url_returns_seven_character_code(self):
        response = self.shorten("https://example.com/a/long/path")

        self.assertEqual(response.status_code, 201)
        result = response.get_json()
        self.assertEqual(result["original_url"], "https://example.com/a/long/path")
        self.assertRegex(result["short_code"], re.compile(r"^[A-Za-z0-9]{7}$"))
        self.assertTrue(result["shortened_url"].endswith("/" + result["short_code"]))

    def test_invalid_empty_and_non_json_requests_are_rejected(self):
        for url in ("", "not a URL", "ftp://example.com"):
            with self.subTest(url=url):
                response = self.shorten(url)
                self.assertEqual(response.status_code, 400)
                self.assertIn("error", response.get_json())

        empty_json = self.client.post("/api/shorten", json={})
        self.assertEqual(empty_json.status_code, 400)

        non_json = self.client.post("/api/shorten", data="url=https://example.com")
        self.assertEqual(non_json.status_code, 400)

    def test_duplicate_url_reuses_existing_code(self):
        first = self.shorten("https://example.com/page").get_json()
        second = self.shorten("https://example.com/page").get_json()

        self.assertEqual(first["short_code"], second["short_code"])
        with closing(sqlite3.connect(self.app.config["DATABASE"])) as connection:
            count = connection.execute("SELECT COUNT(*) FROM urls").fetchone()[0]
        self.assertEqual(count, 1)

    def test_short_code_redirects_to_original_url(self):
        result = self.shorten("https://example.com/redirect-target").get_json()

        response = self.client.get("/" + result["short_code"])
        self.assertEqual(response.status_code, 302)
        self.assertEqual(response.headers["Location"], "https://example.com/redirect-target")

    def test_unknown_or_malformed_short_code_returns_404(self):
        self.assertEqual(self.client.get("/notfound").status_code, 404)
        self.assertEqual(self.client.get("/abc_123").status_code, 404)


if __name__ == "__main__":
    unittest.main()
