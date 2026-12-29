"""Prepare an independent, versioned job snapshot."""

from pathlib import Path
from tempfile import TemporaryDirectory
import openpyxl
import pandas as pd

from .cleaning import prepare_jobs
from .reports import build_reports

HEADERS = "job_no booking_date branch zone salesperson customer mode direction origin destination revenue cost currency invoice_date payment_date status".split()


def read_jobs(path):
    book = openpyxl.load_workbook(path, read_only=True)
    try:
        if "shipments" not in book.sheetnames:
            raise ValueError("Missing shipments tab")
        rows = book["shipments"].rows
        if [c.value for c in next(rows, ())] != HEADERS:
            raise ValueError("Unexpected freight job columns")
        records = []
        for row in rows:
            if len(row) != len(HEADERS) or any(c.data_type in {"e", "f"} for c in row):
                raise ValueError("Check Excel errors, formulas and column count")
            records.append([c.value for c in row])
    finally:
        book.close()
    data = pd.DataFrame(
        records,
        dtype=object,
        columns=HEADERS,
        index=pd.RangeIndex(2, len(records) + 2, name="excel_row"),
    )
    if (
        data.empty
        or data.drop(columns=["invoice_date", "payment_date"]).isna().any().any()
    ):
        raise ValueError("Missing required job fields")
    return data


def prepare(path, destination):
    destination = Path(destination)
    if destination.exists():
        raise FileExistsError("Use a fresh destination for the job snapshot")
    tables, report = build_reports(*prepare_jobs(read_jobs(path)))
    destination.parent.mkdir(exist_ok=True, parents=True)
    with TemporaryDirectory(dir=destination.parent) as temp:
        folder = Path(temp) / "snapshot"
        folder.mkdir()
        for name, table in tables.items():
            file = folder / (name + ".csv")
            table.to_csv(file, index=False, date_format="%Y-%m-%d")
            saved = pd.read_csv(file, dtype=str, keep_default_na=False)
            if len(saved) != len(table) or list(saved) != list(table):
                raise ValueError(f"Failed to reload {name}")
        (folder / "job_quality.md").write_text(report, encoding="utf8")
        folder.rename(destination)
    return len(tables["jobs_working"])
