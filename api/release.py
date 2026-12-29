"""Produce the private server snapshot. Never put its contents in a public build."""

import base64
import gzip
import json
from pathlib import Path

import pandas as pd

from hashlib import sha256
from secrets import compare_digest

from . import crm


def pack(folder: Path):
    from .main import snapshot

    payload = snapshot(folder)
    # Repeated customer and route labels compress better in column order.
    payload["rows"] = pd.DataFrame(payload["rows"], dtype=object).to_dict("list")
    source = json.dumps(
        payload, ensure_ascii=False, allow_nan=False, separators=(",", ":")
    )
    return base64.b64encode(gzip.compress(source.encode(), mtime=0)).decode("ascii")


def matches(data, expected):
    return compare_digest(sha256(data).hexdigest(), expected)


def restore(key):
    with crm.database() as (db, mark):
        db.execute(
            "CREATE TABLE IF NOT EXISTS sar_snapshot (release_id TEXT PRIMARY KEY, content TEXT NOT NULL)"
        )
        if mark == "%s":
            db.execute("ALTER TABLE sar_snapshot ENABLE ROW LEVEL SECURITY")
        row = db.execute(
            f"SELECT content FROM sar_snapshot WHERE release_id={mark}", (key,)
        ).fetchone()
    if row is None:
        return None
    if not matches(row["content"].encode("ascii"), key):
        raise ValueError("Stored release fingerprint mismatch")
    return row["content"]


def persist(key, content):
    with crm.database() as (db, mark):
        db.execute(
            f"INSERT INTO sar_snapshot (release_id,content) VALUES ({mark},{mark}) ON CONFLICT (release_id) DO NOTHING",
            (key, content),
        )
