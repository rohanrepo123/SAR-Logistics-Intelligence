import os
import sqlite3
from contextlib import contextmanager, closing
from datetime import date, datetime
from pathlib import Path
from typing import Literal
from uuid import uuid4
from zoneinfo import ZoneInfo

from fastapi import APIRouter, HTTPException
from pydantic import BaseModel, ConfigDict, Field

router = APIRouter(prefix="/api/enquiries")


class Stage(BaseModel):
    stage: Literal["New", "Quoted", "Won", "Lost"]


class Enquiry(BaseModel):
    model_config = ConfigDict(
        str_strip_whitespace=True, extra="forbid", str_min_length=1, str_max_length=150
    )
    customer: str
    contact: str
    mode: Literal["Air", "Sea"]
    origin: str
    destination: str
    volume: str = Field(description="Expected quantity and unit")
    follow_up: date


@contextmanager
def database():
    url = os.getenv("DATABASE_URL")
    if url:
        import psycopg
        from psycopg.rows import dict_row

        connection = psycopg.connect(url, row_factory=dict_row, prepare_threshold=None)
    else:
        path = Path(
            os.getenv(
                "SAR_DB", Path(__file__).resolve().parents[1] / ".local" / "crm.sqlite3"
            )
        )
        path.parent.mkdir(parents=True, exist_ok=True)
        connection = sqlite3.connect(path)
        connection.row_factory = sqlite3.Row
    with closing(connection), connection:
        yield connection, "%s" if url else "?"


def initialize():
    with database() as (db, _):
        db.execute(
            """CREATE TABLE IF NOT EXISTS sar_enquiries (
            id TEXT PRIMARY KEY, customer TEXT NOT NULL, contact TEXT NOT NULL,
            mode TEXT NOT NULL, origin TEXT NOT NULL, destination TEXT NOT NULL,
            volume TEXT NOT NULL, follow_up DATE NOT NULL,
            stage TEXT NOT NULL CHECK(stage IN ('New','Quoted','Won','Lost')))"""
        )
        if os.getenv("DATABASE_URL"):
            db.execute("ALTER TABLE sar_enquiries ENABLE ROW LEVEL SECURITY")


@router.get("")
def enquiries():
    with database() as (db, _):
        rows = db.execute(
            "SELECT * FROM sar_enquiries ORDER BY follow_up, id"
        ).fetchall()
    return {
        "today": datetime.now(ZoneInfo("Asia/Kolkata")).date(),
        "rows": [dict(row) for row in rows],
    }


@router.post("", status_code=201)
def create(item: Enquiry):
    record = {"id": uuid4().hex, **item.model_dump(mode="json"), "stage": "New"}
    with database() as (db, mark):
        db.execute(
            f"INSERT INTO sar_enquiries (id,customer,contact,mode,origin,destination,volume,follow_up,stage) VALUES ({','.join([mark]*9)})",
            tuple(record.values()),
        )
    return record


@router.patch("/{key}")
def change_stage(key: str, change: Stage):
    with database() as (db, mark):
        updated = db.execute(
            f"UPDATE sar_enquiries SET stage={mark} WHERE id={mark}",
            (change.stage, key),
        )
        if not updated.rowcount:
            raise HTTPException(404, "Unknown enquiry")
    return change
