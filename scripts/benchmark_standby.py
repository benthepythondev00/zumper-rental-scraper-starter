#!/usr/bin/env python3
"""Reproducible latency and schema verifier for Zumper Rental Scraper Standby & Run-Sync APIs."""

from __future__ import annotations

import json
import os
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "python"))
from fetch_zumper import build_run_sync_request, build_standby_request, execute_request  # noqa: E402

REQUIRED_FIELDS = ("listing_id", "name", "address", "city", "state", "price_min", "url", "scraped_at")


def main() -> int:
    token = os.environ.get("APIFY_TOKEN", "").strip()
    if not token:
        print("Set APIFY_TOKEN to run live benchmarks.", file=sys.stderr)
        return 2

    results = []
    # 1. Standby call 1 (cold or warm)
    m, u, b = build_standby_request(["austin-tx"], max_listings=3, include_photos=False)
    s1, t1, r1 = execute_request(token, m, u, b)
    results.append({"endpoint": "standby_call_1", "status": s1, "seconds": t1, "rows": len(r1)})

    # 2. Standby call 2 (warm)
    s2, t2, r2 = execute_request(token, m, u, b)
    results.append({"endpoint": "standby_call_2_warm", "status": s2, "seconds": t2, "rows": len(r2)})

    # 3. Batch run-sync call
    m3, u3, b3 = build_run_sync_request(
        mode="search",
        locations=["austin-tx"],
        max_listings=3,
        include_photos=False,
        only_changes=False,
        max_charge=0.20,
    )
    s3, t3, r3 = execute_request(token, m3, u3, b3)
    results.append({"endpoint": "run_sync_batch", "status": s3, "seconds": t3, "rows": len(r3)})

    missing = [f for f in REQUIRED_FIELDS if r1 and f not in r1[0]]
    print(json.dumps({"benchmarks": results, "missing_fields": missing, "sample": r1[0] if r1 else None}, indent=2))
    return 0 if not missing and len(r1) >= 1 and len(r2) >= 1 and len(r3) >= 1 else 1


if __name__ == "__main__":
    raise SystemExit(main())
