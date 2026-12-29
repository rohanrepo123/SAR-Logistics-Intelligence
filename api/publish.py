"""Release the verified dashboard view directly to the specified Render service."""

import argparse
from hashlib import sha256
from pathlib import Path
import re

import httpx

from .release import pack


def publish(folder, origin):
    data = pack(folder).encode("ascii")
    if not origin:
        print(sha256(data).hexdigest())
        return
    if not re.fullmatch(
        r"https://sar-logistics-review(?:-[a-z0-9]+)?\.onrender\.com", origin
    ):
        raise ValueError("Expected the SAR review service HTTPS origin")
    with httpx.Client(timeout=100, follow_redirects=False) as client:
        if client.get(origin + "/api/jobs").status_code != 401:
            raise RuntimeError("Check access settings before release")
        result = client.put(
            origin + "/internal/release",
            content=data,
            headers={"Content-Type": "application/octet-stream"},
        )
        result.raise_for_status()
        print("Verified job count:", result.json()["jobs"])


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("folder", type=Path)
    parser.add_argument("--origin", help="Omit to print only the release fingerprint")
    args = parser.parse_args()
    publish(args.folder, args.origin)
