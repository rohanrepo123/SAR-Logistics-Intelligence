import os
import unittest
from unittest.mock import patch

from fastapi import FastAPI
from fastapi.testclient import TestClient

from api.access import review_password, reviewer_access


class ReviewAccessTests(unittest.TestCase):
    def setUp(self):
        self.app = FastAPI()
        self.app.middleware("http")(reviewer_access)
        self.password = "isolated-unit-test-value"
        self.app.state.review_password = self.password
        self.client = TestClient(self.app)
        self.addCleanup(self.client.close)

    def test_no_private_routes_without_credentials(self):
        for path in ["/", "/api/jobs", "/api/enquiries", "/docs", "/openapi.json"]:
            with self.subTest(path=path):
                response = self.client.get(path)
                self.assertEqual(response.status_code, 401)
                self.assertIn("Basic", response.headers["www-authenticate"])
        self.assertEqual(
            self.client.get("/docs", auth=("reviewer", "wrong")).status_code, 401
        )
        self.assertEqual(self.client.post("/api/enquiries", json={}).status_code, 401)
        self.assertEqual(
            self.client.patch("/api/enquiries/check", json={}).status_code, 401
        )

    def test_authenticated_docs_and_write_protection(self):
        self.client.auth = ("reviewer", self.password)
        response = self.client.get("/openapi.json")
        self.assertEqual(response.status_code, 200)
        self.assertIn("no-store", response.headers["cache-control"])
        self.assertEqual(
            self.client.post("/api/enquiries", data={"x": "y"}).status_code, 403
        )
        self.assertEqual(
            self.client.post(
                "/api/enquiries", json={}, headers={"Sec-Fetch-Site": "cross-site"}
            ).status_code,
            403,
        )

    def test_no_public_fallback(self):
        with patch.dict(os.environ, {"SAR_HOSTED": "1", "SAR_REVIEW_PASSWORD": ""}):
            with self.assertRaises(ValueError):
                review_password()
        self.app.state.review_password = ""
        self.assertEqual(self.client.get("/docs").status_code, 403)
