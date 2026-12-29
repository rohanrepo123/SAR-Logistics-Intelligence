"""Produce the private server snapshot. Never put its contents in a public build."""

import base64
import gzip
import json
from pathlib import Path

import pandas as pd

from api.main import snapshot


def pack(folder: Path):
    payload = snapshot(folder)
    # Repeated customer and route labels compress better in column order.
    payload["rows"] = pd.DataFrame(payload["rows"], dtype=object).to_dict("list")
    source = json.dumps(
        payload, ensure_ascii=False, allow_nan=False, separators=(",", ":")
    )
    return base64.b64encode(gzip.compress(source.encode(), mtime=0)).decode("ascii")
