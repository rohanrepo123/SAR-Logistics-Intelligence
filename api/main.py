import base64
import gzip
import json
import os
from contextlib import asynccontextmanager
from pathlib import Path

import pandas as pd
from fastapi import FastAPI, HTTPException, Request
from fastapi.staticfiles import StaticFiles

from . import crm, release
from .access import review_password, reviewer_access

ROOT = Path(__file__).resolve().parents[1]


def snapshot(folder):
    data = pd.read_csv(folder / "jobs_working.csv", keep_default_na=False)
    impact = pd.read_csv(folder / "financial_impact_inr.csv")
    duplicates = pd.read_csv(folder / "excluded_duplicates.csv")
    if not data.job_no.is_unique or not (data.revenue_paise - data.cost_paise).equals(
        data.gp_paise
    ):
        raise ValueError("Job reconciliation failed")
    if not data.status.ne("Cancelled").equals(data.in_operating_totals):
        raise ValueError("Check cancelled jobs")
    active = data.loc[data.in_operating_totals].copy()
    if len(data) + len(duplicates) != impact.iloc[0].jobs:
        raise ValueError("Source row mismatch")
    for group, stage in [(data, 2), (active, 4)]:
        if len(group) != impact.iloc[stage].jobs:
            raise ValueError("Job count mismatch")
        for field in ("revenue", "cost", "gp"):
            if group[field + "_paise"].sum() != round(
                impact.iloc[stage][field + "_inr"] * 100
            ):
                raise ValueError("Financial snapshot mismatch")
    queue = pd.read_csv(folder / "job_exceptions.csv")
    if set(queue.job_no) != set(active.loc[active.exceptions.ne(""), "job_no"]):
        raise ValueError("Check exception list")
    for field in ["payment_days", "unpaid_days"]:
        active[field] = pd.to_numeric(active[field].replace("", None)).astype("Int64")
    columns = [
        "job_no",
        "booking_month",
        "branch",
        "zone",
        "salesperson",
        "customer",
        "mode",
        "direction",
        "origin",
        "destination",
        "revenue_paise",
        "cost_paise",
        "gp_paise",
        "status",
        "invoice_date",
        "payment_date",
        "payment_days",
        "unpaid_days",
        "exceptions",
        "review_reasons",
    ]
    report = (folder / "job_quality.md").read_text(encoding="utf-8")
    issues = []
    for line in report.splitlines():
        if " | " in line:
            parts = line.split(" | ")
            if len(parts) == 4 and parts[1].isdigit():
                issues.append(
                    dict(
                        issue=parts[0],
                        count=int(parts[1]),
                        examples=parts[2],
                        decision=parts[3],
                    )
                )
    if not issues:
        raise ValueError("Missing branch review decisions")
    return {
        "rows": active[columns].to_dict("records"),
        "issues": issues,
        "summary": impact.to_dict("records"),
    }


def load_snapshot(packed=None):
    # Hosted previews can use a private copy of the reconciled API response.
    if packed or (packed := os.getenv("SAR_SNAPSHOT")):
        payload = gzip.decompress(base64.b64decode(packed, validate=True))
        data = json.loads(payload)
        rows = pd.DataFrame(data["rows"], dtype=object).to_dict("records")
        data["rows"] = rows
        totals = data["summary"][-1]
        if (
            not data["issues"]
            or len(rows) != totals["jobs"]
            or len({row["job_no"] for row in rows}) != len(rows)
            or any(r["revenue_paise"] - r["cost_paise"] != r["gp_paise"] for r in rows)
        ):
            raise ValueError("Invalid hosted job snapshot")
        for key in ("revenue", "cost", "gp"):
            if sum(r[key + "_paise"] for r in rows) != round(
                totals[key + "_inr"] * 100
            ):
                raise ValueError("Hosted totals do not reconcile")
        return data
    return snapshot(Path(os.getenv("SAR_DATA", ROOT / "outputs" / "jobs-v1")))


@asynccontextmanager
async def lifespan(app):
    app.state.review_password = review_password()
    crm.initialize()
    app.state.release_id = os.getenv("SAR_RELEASE_SHA256")
    if app.state.release_id:
        packed = release.restore(app.state.release_id)
        app.state.snapshot = load_snapshot(packed) if packed else None
    else:
        app.state.snapshot = load_snapshot()
    yield


app = FastAPI(title="SAR Operations", lifespan=lifespan)
app.middleware("http")(reviewer_access)
app.include_router(crm.router)


@app.get("/healthz", include_in_schema=False)
def health():
    return {"status": "ok"}


@app.get("/api/jobs")
def jobs():
    if app.state.snapshot is None:
        raise HTTPException(503, "Waiting for private job data")
    return app.state.snapshot


@app.put("/internal/release", include_in_schema=False)
async def publish(request: Request):
    expected = app.state.release_id
    if not expected or app.state.snapshot is not None:
        raise HTTPException(409, "No pending release")
    data = bytearray()
    async for block in request.stream():
        if len(data) + len(block) > 120000:
            raise HTTPException(413, "Invalid release size")
        data.extend(block)
    if not release.matches(data, expected):
        raise HTTPException(403, "Release mismatch")
    packed = data.decode("ascii")
    prepared = load_snapshot(packed)
    from starlette.concurrency import run_in_threadpool

    await run_in_threadpool(release.persist, expected, packed)
    app.state.snapshot = prepared
    return {"jobs": len(prepared["rows"])}


if (ROOT / "web/dist/index.html").exists():
    app.mount("/", StaticFiles(directory=ROOT / "web/dist", html=True), name="web")
