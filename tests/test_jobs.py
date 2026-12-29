"""Regression checks for the replacement assignment. Never commit private snapshots."""

import unittest
from tempfile import TemporaryDirectory
from pathlib import Path
import os

import pandas as pd
from jobs.cleaning import collection_flags, repeated_rows, parse_date, to_inr
from jobs.pipeline import prepare


class JobRules(unittest.TestCase):
    def test_conflicts_and_exact_copies(self):
        rows = pd.DataFrame({"job_no": ["SAR11", "SAR11"], "cost": [100, 100]})
        self.assertEqual(repeated_rows(rows).tolist(), [False, True])
        rows.loc[1, "cost"] = 111
        with self.assertRaises(ValueError):
            repeated_rows(rows)

    def test_aging_boundary(self):
        now = pd.Timestamp("2026-12-15")
        dates = pd.to_datetime(
            ["2026-10-16", "2026-10-15", None, "2026-10-10", "2026-10-10"]
        )
        receipts = pd.to_datetime([None, None, None, "2026-10-10", "2026-10-08"])
        _, late, paid = collection_flags(pd.Series(dates), pd.Series(receipts), now)
        self.assertEqual(late.tolist(), [False, True, False, False, False])
        self.assertEqual(paid.dropna().tolist(), [0])

    def test_exact_conversion_and_date_trial(self):
        self.assertEqual(to_inr(100, "USD"), 8300)
        self.assertEqual(to_inr(-100, "AED"), -2260)
        self.assertEqual(to_inr(123, "INR"), 123)
        date = pd.Timestamp(2026, 1, 10)
        self.assertEqual(parse_date(date), date)
        self.assertEqual(parse_date(date, True), pd.Timestamp(2026, 10, 1))
        self.assertEqual(parse_date("25/10/2026", True), pd.Timestamp(2026, 10, 25))


@unittest.skipUnless(
    os.getenv("SAR_JOBS_WORKBOOK"),
    "Set SAR_JOBS_WORKBOOK to the private assignment workbook",
)
class JobParity(unittest.TestCase):
    def test_notebook_and_pipeline(self):
        import nbformat
        from nbclient import NotebookClient

        root = Path(__file__).resolve().parents[1]
        path = Path(os.environ["SAR_JOBS_WORKBOOK"]).resolve(strict=True)
        nb = nbformat.read(root / "02_jobs_audit.ipynb", 4)
        (root / ".local").mkdir(exist_ok=True)
        with TemporaryDirectory(dir=root / ".local") as folder:
            baseline = Path(folder) / "notebook"
            generated = Path(folder) / "production"
            setup = nb.cells[1]
            code = setup.source.splitlines()
            for i, line in enumerate(code):
                if line.startswith("source = Path("):
                    code[i] = f"source = Path({str(path)!r})"
                if line.startswith("out = Path("):
                    code[i] = f"out = Path({str(baseline)!r})"
            setup.source = "\n".join(code)
            NotebookClient(nb, kernel_name="python3", timeout=90).execute(cwd=str(root))
            self.assertEqual(prepare(path, generated), 1500)
            self.assertEqual(len(list(baseline.iterdir())), 9)
            self.assertEqual(
                sorted(x.name for x in baseline.iterdir()),
                sorted(x.name for x in generated.iterdir()),
            )
            for item in baseline.iterdir():
                with self.subTest(file=item.name):
                    self.assertTrue(
                        item.read_bytes() == (generated / item.name).read_bytes()
                    )
            with self.assertRaises(FileExistsError):
                prepare(path, generated)
