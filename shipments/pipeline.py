"""Prepare a workbook and publish a complete, new snapshot."""

from pathlib import Path
from tempfile import TemporaryDirectory

import pandas as pd

from .source import read_source
from .cleaning import clean_shipments
from .reports import build_reports


def prepare(source: Path, destination: Path):
    destination = Path(destination).resolve()
    if destination.exists():
        raise FileExistsError(f"Choose a new output directory: {destination}")
    raw = read_source(source)
    clean, flags, amounts = clean_shipments(raw)
    if not clean.shipment_id.is_unique:
        raise ValueError("Duplicate shipment after cleaning")
    for field in ["revenue_paise", "cost_paise", "gp_paise"]:
        if (
            clean[field].sum() + amounts.loc[flags.excluded_copy, field].sum()
            != amounts[field].sum()
        ):
            raise ValueError(f"Reconciliation failed for {field}")
    outputs = build_reports(raw, clean, flags, amounts)
    destination.parent.mkdir(parents=True, exist_ok=True)
    with TemporaryDirectory(dir=destination.parent) as temp:
        stage = Path(temp) / "snapshot"
        stage.mkdir()
        for name, table in outputs.items():
            path = stage / name
            if isinstance(table, str):
                path.write_text(table, encoding="utf-8")
                continue
            table.to_csv(path, index=False, date_format="%Y-%m-%d")
            loaded = pd.read_csv(path, keep_default_na=False, dtype=str)
            expected = table.copy()
            for field in expected.select_dtypes(include="datetime"):
                expected[field] = expected[field].dt.strftime("%Y-%m-%d")
            pd.testing.assert_frame_equal(
                loaded,
                expected.astype("string").fillna("").astype(str),
                check_dtype=False,
            )
        stage.rename(destination)
    return len(clean)
