"""Synthetic tests run without access to the private workbook."""

from datetime import date
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

import pandas as pd
from openpyxl import Workbook

from shipments.cleaning import clean_shipments, interpret_date, paise
from shipments.pipeline import prepare
from shipments.source import fields, headers

ROW = [
    "SHP10",
    date(2025, 10, 14),
    "A1 - DELHI",
    "Example",
    "Rep",
    "ABCDE-XYZAB",
    "FCL",
    2,
    "INR 1,000.01",
    400,
    None,
]


def sample():
    return pd.DataFrame(
        [ROW], columns=fields, dtype=object, index=pd.Index([2], name="excel_row")
    )


class Rules(unittest.TestCase):
    def test_money(self):
        self.assertEqual(paise("INR 1,234.56"), 123456)
        self.assertEqual(paise(-0.01), -1)
        for value in [True, "USD 5", "1,2", 0.001]:
            with self.subTest(value=value), self.assertRaises(ValueError):
                paise(value)

    def test_dates(self):
        for value, status in [
            (None, "invalid"),
            ("29-02-2025", "invalid"),
            ("29-02-2024", "parsed"),
            ("03/20/2026", "parsed"),
            ("01/01/2025", "parsed"),
            ("03/04/2025", "ambiguous"),
        ]:
            with self.subTest(value=value):
                self.assertEqual(interpret_date(value)[1], status)

    def test_repeat_and_conflict(self):
        data = pd.concat([sample(), sample()], ignore_index=True)
        clean, flags, _ = clean_shipments(data)
        self.assertEqual(len(clean), 1)
        self.assertEqual(flags.excluded_copy.tolist(), [False, True])
        data.loc[1, "cost_raw"] = 401
        with self.assertRaisesRegex(ValueError, "Conflicting"):
            clean_shipments(data)

    def test_rejected_inputs(self):
        for field, value in [
            ("shipment_id", None),
            ("containers", 1.5),
            ("containers", True),
            ("containers", 0),
            ("shipment_type", "other"),
            ("tradelane", "bad"),
            ("cost_raw", None),
            ("revenue_raw", None),
            ("zone_raw", " - CITY"),
        ]:
            data = sample()
            data.loc[2, field] = value
            with self.subTest(field=field, value=value), self.assertRaises(ValueError):
                clean_shipments(data)

    def test_missing_ownership_loss_and_disputed_gp(self):
        data = sample()
        data.loc[2, ["customer", "sales_rep", "date_raw", "revenue_raw", "gp_raw"]] = [
            " ",
            None,
            "02/03/2026",
            0,
            5,
        ]
        clean, flags, _ = clean_shipments(data)
        row = clean.loc[2]
        self.assertEqual(row.customer_group, "Unknown customer")
        self.assertEqual(row.sales_rep_group, "Unassigned")
        self.assertEqual(row.shipment_month, "Unresolved")
        self.assertEqual(row.gp_paise, -40000)
        self.assertTrue(pd.isna(row.gp_pct))
        self.assertTrue(
            flags.loc[2, ["negative_gp", "zero_revenue", "gp_disagreement"]].all()
        )
        self.assertEqual(row.gp_source, "disputed")


class WorkbookRun(unittest.TestCase):
    def setUp(self):
        directory = tempfile.TemporaryDirectory(dir=Path.cwd())
        self.addCleanup(directory.cleanup)
        self.root = Path(directory.name)
        self.path = self.root / "source.xlsx"
        self.dest = self.root / "snapshot"
        self.book = Workbook()
        self.sheet = self.book.active
        self.sheet.title = "Raw Data"
        self.sheet.append(headers)
        self.sheet.append(ROW)
        self.book.save(self.path)

    def test_new_workbook(self):
        self.assertEqual(prepare(self.path, self.dest), 1)
        row = pd.read_csv(self.dest / "shipments_clean.csv").iloc[0]
        self.assertEqual(row.gp_paise, 60001)
        self.assertEqual(row.gp_source, "calculated")
        self.assertTrue(pd.read_csv(self.dest / "review_queue.csv").empty)
        self.assertIn(
            "Supplied GP on 0 rows", (self.dest / "data_quality_report.md").read_text()
        )
        with self.assertRaises(FileExistsError):
            prepare(self.path, self.dest)

    def test_bad_input(self):
        for cell, value in [("A1", "Unknown"), ("A1", headers[0]), ("I2", "#REF!")]:
            self.sheet[cell] = value
            if cell == "A1" and value == headers[0]:
                self.sheet["I2"] = "=5+6"
            self.book.save(self.path)
            with self.assertRaises(ValueError):
                prepare(self.path, self.dest)
            self.assertFalse(self.dest.exists())

    def test_interrupted_write(self):
        with patch.object(pd.DataFrame, "to_csv", side_effect=OSError("disk full")):
            with self.assertRaisesRegex(OSError, "disk full"):
                prepare(self.path, self.dest)
        self.assertFalse(self.dest.exists())
        self.assertEqual(prepare(self.path, self.dest), 1)
