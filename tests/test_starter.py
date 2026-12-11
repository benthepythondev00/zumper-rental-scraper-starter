import json
import subprocess
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "python"))

import fetch_zumper  # noqa: E402


SAMPLE_ROW = {
    "source": "zumper.com",
    "scraped_at": "2026-12-11T00:09:51.395394+00:00",
    "listing_id": 28784713,
    "url": "https://www.zumper.com/apartment-buildings/p11626/mueller-flats-apartments-windsor-park-austin-tx",
    "name": "Mueller Flats Apartments",
    "address": "1071 Clayton Ln, Austin, TX 78723",
    "city": "Austin",
    "state": "TX",
    "zipcode": "78723",
    "neighborhood": "Windsor Park",
    "price_min": 943,
    "price_max": 1694,
    "beds_min": 1,
    "beds_max": 2,
    "baths_min": 1,
    "rating": 9.3,
    "phone": "(512) 910-7769",
    "agent_name": "Mueller Flats Apartments",
    "brokerage_name": None,
    "date_available": "2025-08-20",
    "pets_allowed": ["Dogs", "Cats"],
    "amenities": ["Air Conditioning", "Dishwasher"],
    "lead_score": 72,
}


def resolve_dot_path(payload, path: str):
    cur = payload
    for part in path.split("."):
        if part.isdigit():
            cur = cur[int(part)]
        else:
            cur = cur[part]
    return cur


class StarterRepoTests(unittest.TestCase):
    def test_python_standby_request_clamps_limits(self) -> None:
        method, url, body = fetch_zumper.build_standby_request(
            locations=["austin-tx", "denver-co", "miami-fl", "chicago-il", "seattle-wa", "boston-ma"],
            max_listings=50,
            max_price=2500,
            min_beds=1,
            include_photos=False,
        )
        self.assertEqual(method, "GET")
        self.assertIsNone(body)
        self.assertIn("maxListings=20", url)
        self.assertIn("maxPrice=2500", url)
        self.assertNotIn("boston-ma", url)

    def test_python_monitor_request_sets_diff_and_spend_cap(self) -> None:
        method, url, body = fetch_zumper.build_run_sync_request(
            mode="monitor",
            locations=["austin-tx"],
            only_changes=True,
            only_price_drops=True,
            monitor_id="austin-drops",
            first_run_mode="seedOnly",
            max_charge=0.75,
        )
        self.assertEqual(method, "POST")
        self.assertIn("maxTotalChargeUsd=0.7500", url)
        self.assertTrue(body["onlyChanges"])
        self.assertTrue(body["onlyPriceDrops"])
        self.assertEqual(body["monitorId"], "austin-drops")

    def test_clay_enrichment_template_paths_resolve_against_real_schema(self) -> None:
        raw = (ROOT / "clay" / "clay-zumper-enrichment.json").read_text(encoding="utf-8")
        self.assertNotIn("apify_api_", raw.casefold())
        tpl = json.loads(raw)
        for key in ("standbyCitySearch", "directUrlEnrichment"):
            preset = tpl["templates"][key]
            for fp in preset["fieldPaths"]:
                # Every declared Clay dot-path must exist in the returned array schema
                _ = resolve_dot_path([SAMPLE_ROW], fp)

    def test_node_starter_request_builder(self) -> None:
        node_script = (
            "import assert from 'node:assert/strict';"
            "import { buildRequest, parseArgs } from './node/fetch_zumper.mjs';"
            "const r = buildRequest(parseArgs(['--mode','standby','--locations','austin-tx','--max-listings','99']));"
            "assert.equal(r.method, 'GET');"
            "assert.ok(r.url.includes('maxListings=20'));"
            "const m = buildRequest(parseArgs(['--mode','monitor','--only-price-drops','--monitor-id','tx-1']));"
            "assert.equal(m.method, 'POST');"
            "assert.equal(m.body.onlyPriceDrops, true);"
            "assert.equal(m.body.monitorId, 'tx-1');"
        )
        proc = subprocess.run(["node", "--input-type=module", "-e", node_script], cwd=ROOT, capture_output=True, text=True)
        self.assertEqual(proc.returncode, 0, proc.stderr or proc.stdout)


if __name__ == "__main__":
    unittest.main()
