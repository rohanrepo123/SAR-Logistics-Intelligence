"""Run the private reference notebook in an isolated kernel and compare every export."""

import os
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest

from shipments.pipeline import prepare


@unittest.skipUnless(
    os.environ.get("SAR_WORKBOOK"), "Set SAR_WORKBOOK for notebook comparison"
)
class NotebookParity(unittest.TestCase):
    def test_all_exports(self):
        import nbformat
        from nbclient import NotebookClient

        root = Path(__file__).resolve().parents[1]
        source = Path(os.environ["SAR_WORKBOOK"]).resolve(strict=True)
        notebook = nbformat.read(root / "01_data_cleaning.ipynb", as_version=4)
        (root / ".local").mkdir(exist_ok=True)
        with TemporaryDirectory(dir=root / ".local") as temp:
            baseline = Path(temp) / "reference"
            target = Path(temp) / "production"
            setup = nbformat.v4.new_code_cell(
                f"SOURCE = Path({str(source)!r})\nOUT = Path({str(baseline)!r})"
            )
            notebook.cells.insert(2, setup)
            NotebookClient(notebook, kernel_name="python3", timeout=90).execute(
                cwd=str(root)
            )
            self.assertEqual(prepare(source, target), 198)
            self.assertEqual(len(list(baseline.iterdir())), 6)
            self.assertEqual(
                sorted(p.name for p in baseline.iterdir()),
                sorted(p.name for p in target.iterdir()),
            )
            for expected in baseline.iterdir():
                with self.subTest(export=expected.name):
                    self.assertTrue(
                        expected.read_bytes() == (target / expected.name).read_bytes(),
                        f"Output differs from notebook: {expected.name}",
                    )
