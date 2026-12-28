"""Read the source workbook with Excel row numbers intact."""

import pandas as pd
from openpyxl import load_workbook

fields = [
    "shipment_id",
    "date_raw",
    "zone_raw",
    "customer",
    "sales_rep",
    "tradelane",
    "shipment_type",
    "containers",
    "revenue_raw",
    "cost_raw",
    "gp_raw",
]
headers = [
    "Shipment ID",
    "Shipment Date",
    "Zone",
    "Customer Name",
    "Sales Rep",
    "Tradelane",
    "Shipment Type",
    "Containers",
    "Revenue (INR)",
    "Cost (INR)",
    "GP (INR)",
]


def read_source(path):
    book = load_workbook(path, read_only=True)
    try:
        if "Raw Data" not in book.sheetnames:
            raise ValueError("Missing Raw Data sheet")
        cells = book["Raw Data"].rows
        if [c.value for c in next(cells, ())] != headers:
            raise ValueError("Review changed column names or order")
        records = []
        for row in cells:
            if any(c.data_type in {"e", "f"} for c in row):
                raise ValueError("Review formulas or Excel errors before continuing")
            records.append([c.value for c in row])
        # Ignore only empty trailing worksheet padding, preserving interior row numbers.
        while records and all(x is None for x in records[-1]):
            records.pop()
        if not records:
            raise ValueError("No shipments found")
        return pd.DataFrame(
            records,
            columns=fields,
            dtype=object,
            index=pd.RangeIndex(2, len(records) + 2, name="excel_row"),
        )
    finally:
        book.close()
