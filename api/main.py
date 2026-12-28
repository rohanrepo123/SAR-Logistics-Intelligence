import os
from contextlib import asynccontextmanager
from pathlib import Path

import pandas as pd
from fastapi import FastAPI
from fastapi.staticfiles import StaticFiles

from . import crm

ROOT = Path(__file__).resolve().parents[1]


def snapshot(folder):
    def read(name):
        return pd.read_csv(folder / (name + ".csv"), keep_default_na=False)

    data = read("shipments_clean")
    review = read("review_queue")
    if not data.shipment_id.is_unique or not (
        data.revenue_paise - data.cost_paise
    ).equals(data.gp_paise):
        raise ValueError("Shipment reconciliation failed")
    if not set(review.shipment_id).issubset(data.shipment_id):
        raise ValueError("Review queue does not match snapshot")
    columns = [
        "shipment_id",
        "shipment_month",
        "zone",
        "sales_rep_group",
        "shipment_type",
        "tradelane",
        "customer_group",
        "revenue_paise",
        "cost_paise",
        "gp_paise",
    ]
    flagged = read("flagged_records")
    text_rows = flagged.issues.str.split(", ").apply(
        lambda issues: "text_revenue" in issues
    )
    excluded = flagged.loc[~flagged.included]
    summary = read("financial_summary")
    if len(data) + len(excluded) != summary.iloc[0].rows:
        raise ValueError("Source and final row counts differ")
    for field in ["revenue", "cost", "gp"]:
        retained = int(data[field + "_paise"].sum())
        removed = int(excluded[field + "_paise"].sum())
        if retained != round(
            summary.iloc[-1][field + "_inr"] * 100
        ) or retained + removed != round(summary.iloc[0][field + "_inr"] * 100):
            raise ValueError("Snapshot totals differ from the financial report")
    shipments = data[columns].merge(
        review[["shipment_id", "review_reasons"]], how="left", validate="one_to_one"
    )
    return {
        "rows": shipments.fillna({"review_reasons": ""}).to_dict("records"),
        "issues": read("quality_issues").to_dict("records"),
        "summary": summary.to_dict("records"),
        "textRevenue": int(flagged.loc[text_rows, "revenue_paise"].sum()) / 100,
        "missingGP": int(flagged.loc[flagged.gp_raw.eq(""), "gp_paise"].sum()) / 100,
        "examples": flagged[["excel_row", "shipment_id", "issues", "included"]].to_dict(
            "records"
        ),
    }


@asynccontextmanager
async def lifespan(app):
    app.state.snapshot = snapshot(
        Path(os.getenv("SAR_DATA", ROOT / "outputs" / "phase2"))
    )
    crm.initialize()
    yield


app = FastAPI(title="SAR Operations", lifespan=lifespan)
app.include_router(crm.router)


@app.get("/api/shipments")
def shipments():
    return app.state.snapshot


if (ROOT / "web/dist/index.html").exists():
    app.mount("/", StaticFiles(directory=ROOT / "web/dist", html=True), name="web")
