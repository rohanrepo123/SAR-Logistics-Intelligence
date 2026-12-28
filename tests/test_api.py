import os
import unittest
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import patch

from fastapi import FastAPI
from fastapi.testclient import TestClient

from api import crm
from api.main import app


class EnquiryTests(unittest.TestCase):
    def setUp(self):
        folder = TemporaryDirectory(dir=Path.cwd())
        self.addCleanup(folder.cleanup)
        environment = patch.dict(
            os.environ,
            {"DATABASE_URL": "", "SAR_DB": str(Path(folder.name) / "test.sqlite3")},
        )
        environment.start()
        self.addCleanup(environment.stop)
        crm.initialize()
        api = FastAPI()
        api.include_router(crm.router)
        self.client = TestClient(api)
        self.addCleanup(self.client.close)
        self.path = "/api/enquiries"
        self.entry = dict(
            customer="Example",
            contact="Sales desk",
            origin="Delhi",
            destination="London",
            volume="15 kg",
            mode="Air",
            follow_up="2025-01-01",
        )

    def test_persistence(self):
        response = self.client.post(self.path, json=self.entry)
        self.assertEqual(response.status_code, 201)
        row = response.json()
        self.assertEqual(row["stage"], "New")
        for stage in ["Quoted", "Won", "Lost"]:
            result = self.client.patch(
                self.path + "/" + row["id"], json={"stage": stage}
            )
            self.assertEqual(result.status_code, 200)
            crm.initialize()
            saved = self.client.get(self.path).json()["rows"]
            self.assertEqual(saved, [{**row, "stage": stage}])

    def test_invalid(self):
        for change in [
            dict(customer="  "),
            dict(mode="Truck"),
            dict(follow_up="2025-02-30"),
            dict(stage="Won"),
        ]:
            self.assertEqual(
                self.client.post(self.path, json={**self.entry, **change}).status_code,
                422,
            )
        self.assertEqual(
            self.client.patch(
                self.path + "/unknown", json={"stage": "Won"}
            ).status_code,
            404,
        )
        self.assertEqual(
            self.client.patch(
                self.path + "/unknown", json={"stage": "Invalid"}
            ).status_code,
            422,
        )
        self.assertEqual(self.client.get(self.path).json()["rows"], [])


@unittest.skipUnless(
    os.getenv("SAR_DATA"), "Set SAR_DATA to test the private shipment API"
)
class SnapshotTests(unittest.TestCase):
    def test_totals(self):
        with TestClient(app) as client:
            response = client.get("/api/shipments")
            self.assertEqual(response.status_code, 200)
            data = response.json()
            rows = data["rows"]
            self.assertEqual(len(rows), 198)
            self.assertEqual(sum(r["revenue_paise"] for r in rows), 8749227516)
            self.assertEqual(sum(r["gp_paise"] for r in rows), 2809390301)
            self.assertEqual(sum(bool(r["review_reasons"]) for r in rows), 36)
            self.assertEqual(len(data["examples"]), 87)
            self.assertEqual(data["textRevenue"], 3989557.13)
            self.assertEqual(data["missingGP"], 517044.25)
