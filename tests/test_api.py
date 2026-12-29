import os
import unittest
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import patch

from fastapi import FastAPI
from fastapi.testclient import TestClient

from api import crm
from api.main import app
from api.release import pack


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
    os.getenv("SAR_DATA"), "Set SAR_DATA to verify the private job snapshot"
)
class SnapshotTests(unittest.TestCase):
    def test_private_release(self):
        from hashlib import sha256

        blob = pack(Path(os.environ["SAR_DATA"])).encode("ascii")
        with TemporaryDirectory(dir=Path.cwd()) as directory, patch.dict(
            os.environ,
            {
                "SAR_REVIEW_PASSWORD": "local-check-only-example",
                "SAR_RELEASE_SHA256": sha256(blob).hexdigest(),
                "DATABASE_URL": "",
                "SAR_DB": str(Path(directory) / "test.sqlite3"),
            },
        ):
            with TestClient(app) as client:
                self.assertEqual(client.get("/healthz").status_code, 200)
                self.assertEqual(client.get("/api/jobs").status_code, 401)
                self.assertEqual(
                    client.put("/internal/release", content=b"wrong").status_code, 403
                )
                self.assertEqual(
                    client.put("/internal/release", content=blob).json(), {"jobs": 1385}
                )
                self.assertEqual(
                    client.put("/internal/release", content=blob).status_code, 409
                )
                self.assertEqual(client.get("/api/jobs").status_code, 401)
            with TestClient(app) as restarted:
                restarted.auth = ("reviewer", "local-check-only-example")
                self.assertEqual(len(restarted.get("/api/jobs").json()["rows"]), 1385)

    def test_totals(self):
        with patch.dict(
            os.environ, {"SAR_REVIEW_PASSWORD": "local-check-only-example"}
        ), TestClient(app) as client:
            client.auth = ("reviewer", "local-check-only-example")
            response = client.get("/api/jobs")
            self.assertEqual(response.status_code, 200)
            data = response.json()
            packed = pack(Path(os.environ["SAR_DATA"]))
            with patch("api.main.os.getenv", return_value=packed):
                from api.main import load_snapshot

                self.assertEqual(load_snapshot(), data)
            rows = data["rows"]
            self.assertEqual(len(rows), 1385)
            self.assertEqual(sum(r["revenue_paise"] for r in rows), 36135415941)
            self.assertEqual(sum(r["gp_paise"] for r in rows), 5131699945)
            self.assertEqual(sum(bool(r["exceptions"]) for r in rows), 209)
            self.assertEqual(len(data["issues"]), 15)
            days = [r["payment_days"] for r in rows if r["payment_days"] is not None]
            self.assertEqual(len(days), 449)
            self.assertAlmostEqual(sum(days) / len(days), 42.66, places=2)
            self.assertEqual(sum(r["booking_month"] == "Unresolved" for r in rows), 1)
