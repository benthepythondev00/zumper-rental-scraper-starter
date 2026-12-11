#!/usr/bin/env python3
"""Zero-dependency Python starter for Zumper Rental Scraper (Standby HTTP + Rent-Drop Monitor).

Usage:
    export APIFY_TOKEN="apify_api_..."
    python3 python/fetch_zumper.py --mode standby --locations austin-tx --max-listings 5
    python3 python/fetch_zumper.py --mode monitor --locations austin-tx,denver-co --monitor-id sunbelt-drops --only-price-drops --first-run seedOnly
    python3 python/fetch_zumper.py --mode direct --urls "https://www.zumper.com/apartment-buildings/p11626/mueller-flats-apartments-windsor-park-austin-tx"
"""

from __future__ import annotations

import argparse
import csv
import json
import os
import sys
import time
from typing import Any, Dict, List, Optional, Tuple
from urllib.error import HTTPError, URLError
from urllib.parse import urlencode
from urllib.request import Request, urlopen

STANDBY_URL = "https://benthepythondev--zumper-rental-scraper.apify.actor/"
RUN_SYNC_URL = (
    "https://api.apify.com/v2/acts/benthepythondev~zumper-rental-scraper/run-sync-get-dataset-items"
)

CSV_COLUMNS = [
    "listing_id",
    "name",
    "city",
    "state",
    "zipcode",
    "address",
    "price_min",
    "price_max",
    "beds_min",
    "beds_max",
    "baths_min",
    "rating",
    "phone",
    "agent_name",
    "brokerage_name",
    "lead_score",
    "change_type",
    "previous_price_min",
    "price_change_amount",
    "price_change_percent",
    "days_since_last_change",
    "url",
    "scraped_at",
]


def parse_csv_arg(value: str) -> List[str]:
    return [part.strip() for part in (value or "").split(",") if part.strip()]


def build_standby_request(
    locations: List[str],
    property_type: str = "apartments-for-rent",
    max_listings: int = 10,
    min_price: Optional[int] = None,
    max_price: Optional[int] = None,
    min_beds: Optional[int] = None,
    max_beds: Optional[int] = None,
    include_photos: bool = False,
    airbnb_friendly: bool = False,
) -> Tuple[str, str, Optional[Dict[str, Any]]]:
    params: Dict[str, Any] = {
        "locations": ",".join(locations[:5] or ["austin-tx"]),
        "propertyType": property_type,
        "maxListings": max(1, min(20, int(max_listings))),
        "includePhotos": "true" if include_photos else "false",
    }
    if airbnb_friendly:
        params["airbnbFriendly"] = "true"
    if min_price is not None:
        params["minPrice"] = int(min_price)
    if max_price is not None:
        params["maxPrice"] = int(max_price)
    if min_beds is not None:
        params["minBeds"] = int(min_beds)
    if max_beds is not None:
        params["maxBeds"] = int(max_beds)
    return "GET", f"{STANDBY_URL}?{urlencode(params)}", None


def build_run_sync_request(
    mode: str,
    locations: Optional[List[str]] = None,
    urls: Optional[List[str]] = None,
    property_type: str = "apartments-for-rent",
    max_listings: int = 25,
    max_pages: int = 20,
    min_price: Optional[int] = None,
    max_price: Optional[int] = None,
    min_beds: Optional[int] = None,
    max_beds: Optional[int] = None,
    include_photos: bool = False,
    airbnb_friendly: bool = False,
    only_changes: bool = True,
    only_price_drops: bool = False,
    monitor_id: Optional[str] = None,
    first_run_mode: str = "seedOnly",
    max_charge: float = 0.75,
) -> Tuple[str, str, Dict[str, Any]]:
    qs = urlencode(
        {
            "memory": 512,
            "timeout": 240,
            "maxTotalChargeUsd": f"{max(0.01, float(max_charge)):.4f}",
        }
    )
    if mode == "direct":
        payload: Dict[str, Any] = {
            "mode": "direct_urls",
            "listingUrls": urls or [],
            "maxListings": max(1, int(max_listings)),
            "includePhotos": bool(include_photos),
            "useApifyProxy": True,
        }
        return "POST", f"{RUN_SYNC_URL}?{qs}", payload

    payload = {
        "mode": "search",
        "locations": locations or ["austin-tx"],
        "propertyType": property_type,
        "maxListings": max(1, int(max_listings)),
        "maxPages": max(1, int(max_pages)),
        "includePhotos": bool(include_photos),
        "useApifyProxy": True,
        "onlyChanges": bool(only_changes),
        "onlyPriceDrops": bool(only_price_drops),
        "firstRunMode": first_run_mode,
    }
    if monitor_id:
        payload["monitorId"] = monitor_id
    if airbnb_friendly:
        payload["airbnbFriendly"] = True
    if min_price is not None:
        payload["minPrice"] = int(min_price)
    if max_price is not None:
        payload["maxPrice"] = int(max_price)
    if min_beds is not None:
        payload["minBeds"] = int(min_beds)
    if max_beds is not None:
        payload["maxBeds"] = int(max_beds)
    return "POST", f"{RUN_SYNC_URL}?{qs}", payload


def execute_request(
    token: str,
    method: str,
    url: str,
    body: Optional[Dict[str, Any]] = None,
    timeout: int = 90,
) -> Tuple[int, float, List[Dict[str, Any]]]:
    headers = {
        "Authorization": f"Bearer {token}",
        "Accept": "application/json",
    }
    data = None
    if body is not None:
        headers["Content-Type"] = "application/json"
        data = json.dumps(body).encode("utf-8")
    req = Request(url, data=data, headers=headers, method=method)
    t0 = time.monotonic()
    try:
        with urlopen(req, timeout=timeout) as resp:
            status = resp.status
            raw = resp.read().decode("utf-8")
    except HTTPError as exc:
        detail = exc.read().decode("utf-8", errors="replace")[:400]
        raise RuntimeError(f"HTTP {exc.code} from Zumper API: {detail}") from None
    except URLError as exc:
        raise RuntimeError(f"Network error contacting Zumper API: {exc}") from None
    elapsed = round(time.monotonic() - t0, 2)
    parsed = json.loads(raw)
    rows = parsed if isinstance(parsed, list) else [parsed]
    return status, elapsed, rows


def write_csv(rows: List[Dict[str, Any]], output_path: str) -> None:
    with open(output_path, "w", newline="", encoding="utf-8") as fh:
        writer = csv.DictWriter(fh, fieldnames=CSV_COLUMNS, extrasaction="ignore")
        writer.writeheader()
        for row in rows:
            writer.writerow(row)


def main(argv: Optional[List[str]] = None) -> int:
    parser = argparse.ArgumentParser(description="Fetch live Zumper rental listings via Apify.")
    parser.add_argument("--mode", choices=["standby", "monitor", "direct"], default="standby")
    parser.add_argument("--locations", default="austin-tx", help="Comma-separated city slugs")
    parser.add_argument("--urls", default="", help="Comma-separated Zumper URLs (direct mode)")
    parser.add_argument("--property-type", default="apartments-for-rent")
    parser.add_argument("--max-listings", type=int, default=5)
    parser.add_argument("--max-pages", type=int, default=20)
    parser.add_argument("--min-price", type=int, default=None)
    parser.add_argument("--max-price", type=int, default=None)
    parser.add_argument("--min-beds", type=int, default=None)
    parser.add_argument("--max-beds", type=int, default=None)
    parser.add_argument("--include-photos", action="store_true")
    parser.add_argument("--airbnb-friendly", action="store_true")
    parser.add_argument("--only-price-drops", action="store_true")
    parser.add_argument("--monitor-id", default="zumper-starter-monitor")
    parser.add_argument("--first-run", choices=["seedOnly", "emitAll"], default="seedOnly")
    parser.add_argument("--max-charge", type=float, default=0.50)
    parser.add_argument("--csv-out", default="", help="Optional path to save CSV rows")
    args = parser.parse_args(argv)

    token = os.environ.get("APIFY_TOKEN", "").strip()
    if not token:
        print("Error: set APIFY_TOKEN in your environment first.", file=sys.stderr)
        return 2

    if args.mode == "standby":
        method, url, body = build_standby_request(
            locations=parse_csv_arg(args.locations),
            property_type=args.property_type,
            max_listings=args.max_listings,
            min_price=args.min_price,
            max_price=args.max_price,
            min_beds=args.min_beds,
            max_beds=args.max_beds,
            include_photos=args.include_photos,
            airbnb_friendly=args.airbnb_friendly,
        )
    else:
        method, url, body = build_run_sync_request(
            mode=args.mode,
            locations=parse_csv_arg(args.locations),
            urls=parse_csv_arg(args.urls),
            property_type=args.property_type,
            max_listings=args.max_listings,
            max_pages=args.max_pages,
            min_price=args.min_price,
            max_price=args.max_price,
            min_beds=args.min_beds,
            max_beds=args.max_beds,
            include_photos=args.include_photos,
            airbnb_friendly=args.airbnb_friendly,
            only_changes=(args.mode == "monitor"),
            only_price_drops=args.only_price_drops,
            monitor_id=args.monitor_id,
            first_run_mode=args.first_run,
            max_charge=args.max_charge,
        )

    status, elapsed, rows = execute_request(token, method, url, body)
    print(f"# HTTP {status} | {len(rows)} rows | {elapsed}s", file=sys.stderr)
    if args.csv_out:
        write_csv(rows, args.csv_out)
        print(f"# Wrote CSV to {args.csv_out}", file=sys.stderr)
    print(json.dumps(rows, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
