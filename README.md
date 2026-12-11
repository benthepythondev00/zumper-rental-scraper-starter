# Zumper Rental Scraper Starter (Python, Node.js, n8n, Clay, Standby API)

Open-core starter kit, Clay HTTP enrichment templates, n8n workflows, and reproducible latency benchmarks for [Zumper Scraper: Apartments for Rent + Rent Change Monitor](https://apify.com/benthepythondev/zumper-rental-scraper) (`benthepythondev/zumper-rental-scraper`).

Zumper does not publish a public developer API for rental listings or rent histories. This starter connects directly to the live `benthepythondev/zumper-rental-scraper` Standby HTTP endpoint (`~1.3s` warm responses) and stateful rent-drop monitor (`1,632/1,633` succeeded runs = **99.94%** over the 30 days to December 11, 2026 on Apify Store). Zero external dependencies in Python and Node.js.

## What is included

| Component | Path | Purpose |
|---|---|---|
| Python starter CLI | `python/fetch_zumper.py` | Zero-dependency Python 3.9+ script for Standby GET, stateful rent-drop monitor, direct URL lookup, and CSV export |
| Node.js starter CLI | `node/fetch_zumper.mjs` | Zero-dependency Node 18+ ESM client for Standby GET, monitor diffs, and direct listing URLs |
| Clay HTTP enrichment template | `clay/clay-zumper-enrichment.json` | Copy-paste Clay HTTP API column config (city search + direct URL enrichment) with exact dot-notation field paths and `clay/sample-markets.csv` |
| n8n community node | [`benthepythondev00/n8n-nodes-zumper-rental`](https://github.com/benthepythondev00/n8n-nodes-zumper-rental) | Dedicated n8n node (`Search Rentals`, `Monitor Rent Drops & Changes`, `Scrape Direct URLs`, AI Agent tool) |
| n8n daily alert workflow | `n8n/n8n-zumper-rental-alerts.json` | Importable n8n workflow that runs daily with `onlyPriceDrops: true` and emails sorted rent cuts |
| Latency benchmark script | `scripts/benchmark_standby.py` | Reproducible verifier measuring warm/cold Standby and batch `run-sync` latency on your own Apify token |

## Live Standby API & batch latency benchmarks

Measured on December 11, 2026 against the live production Actor (`austin-tx`, `apartments-for-rent`, `maxListings=3`):

| Endpoint mode | HTTP method & URL | Status | Latency | Row cap | Pricing behavior |
|---|---|---:|---:|---:|---|
| **Standby HTTP (warm)** | `GET https://benthepythondev--zumper-rental-scraper.apify.actor/` | 200 | **1.33s** | 20 / call | Charged per returned listing; $0 on 400/404/502/504 |
| **Standby HTTP (cold)** | `GET https://benthepythondev--zumper-rental-scraper.apify.actor/` | 200 | **4.45s** | 20 / call | Charged per returned listing; $0 on 400/404/502/504 |
| **Batch / Rent-Drop Monitor** | `POST https://api.apify.com/v2/acts/benthepythondev~zumper-rental-scraper/run-sync-get-dataset-items` | 201 | **4.97s** | 10,000 / city | $0 for unchanged rows when `onlyChanges: true` |

Run `APIFY_TOKEN=... python3 scripts/benchmark_standby.py` to reproduce these numbers on your own account.

## Quick start (60 seconds)

Get a free Apify API token at [console.apify.com/settings/integrations](https://console.apify.com/settings/integrations) ($5/month free usage included).

### 1. Fast Standby HTTP curl (~1.3s warm)

```bash
curl -s "https://benthepythondev--zumper-rental-scraper.apify.actor/?locations=austin-tx&propertyType=apartments-for-rent&maxListings=5&includePhotos=false" \
  -H "Authorization: Bearer $APIFY_TOKEN"
```

### 2. Python (stdlib only, no pip install)

```bash
export APIFY_TOKEN="apify_api_..."

# Fast Standby search + save CSV
python3 python/fetch_zumper.py --mode standby --locations austin-tx,denver-co --max-listings 10 --csv-out rentals.csv

# Stateful daily rent-drop monitor (first run seeds baseline quietly, future runs emit price cuts only)
python3 python/fetch_zumper.py --mode monitor --locations austin-tx --max-price 3000 --min-beds 1 \
  --only-price-drops --monitor-id austin-drops-under-3000 --first-run seedOnly --max-charge 0.75
```

### 3. Node.js 18+ (zero dependencies)

```bash
export APIFY_TOKEN="apify_api_..."
node node/fetch_zumper.mjs --mode standby --locations austin-tx --max-listings 5
```

### 4. Clay HTTP API enrichment

See [clay/CLAY-ENRICHMENT-GUIDE.md](clay/CLAY-ENRICHMENT-GUIDE.md) and [clay/clay-zumper-enrichment.json](clay/clay-zumper-enrichment.json). Import [clay/sample-markets.csv](clay/sample-markets.csv) into Clay, add an **HTTP API (Headers)** connection with `Authorization: Bearer <APIFY_TOKEN>`, point the HTTP API column at `https://benthepythondev--zumper-rental-scraper.apify.actor/?locations=@city_slug&maxListings=5&includePhotos=false`, and extract `0.name`, `0.price_min`, `0.price_max`, `0.phone`, `0.agent_name`, `0.lead_score`, and `0.url`.

### 5. n8n automation

- **Dedicated Community Node:** Install or build [benthepythondev00/n8n-nodes-zumper-rental](https://github.com/benthepythondev00/n8n-nodes-zumper-rental) for typed fields across Standby Search, Rent-Drop Monitoring, and Direct URL lookup (`usableAsTool: true` for n8n AI Agents).
- **Ready-to-import workflow JSON:** Import [n8n/n8n-zumper-rental-alerts.json](n8n/n8n-zumper-rental-alerts.json) for a daily schedule that runs `onlyPriceDrops: true` and emails a sorted rent-drop digest.

## Real output schema example (December 11, 2026)

Every listing returns up to 32 structured fields (real Austin, TX row returned from the live Standby endpoint):

```json
{
  "source": "zumper.com",
  "scraped_at": "2026-12-11T00:09:51.395394+00:00",
  "listing_id": 28784713,
  "url": "https://www.zumper.com/apartment-buildings/p11626/mueller-flats-apartments-windsor-park-austin-tx",
  "name": "Mueller Flats Apartments",
  "address": "1071 Clayton Ln, Austin, TX 78723",
  "street": "1071 Clayton Ln",
  "city": "Austin",
  "state": "TX",
  "zipcode": "78723",
  "neighborhood": "Windsor Park",
  "latitude": 30.31853,
  "longitude": -97.703419,
  "price_min": 943,
  "price_max": 1694,
  "beds_min": 1,
  "beds_max": 2,
  "baths_min": 1,
  "baths_max": 2,
  "rating": 9.3,
  "property_type": "Apartment",
  "amenities": ["Air Conditioning", "Carpet", "In-Unit Laundry", "Walk-in Closet", "Hardwood Floor", "Dishwasher"],
  "pets_allowed": ["Dogs", "Cats"],
  "phone": "(512) 910-7769",
  "agent_name": "Mueller Flats Apartments",
  "brokerage_name": null,
  "feed_name": "yardi",
  "date_available": "2025-08-20",
  "has_fees": true,
  "image_count": 10,
  "lead_score": 72
}
```

When `onlyChanges: true` is enabled, rows also include `change_type` (`new`, `price_changed`, or `details_changed`), `monitor_id`, `first_seen_at`, `detected_at`, `days_since_last_change`, `previous_price_min`, `previous_price_max`, `price_change_amount`, and `price_change_percent`.

## Comparing Zumper rental scrapers & APIs (verified December 11, 2026)

| Option | 30-day Apify reliability | Built-in rent-drop diffs | Standby HTTP API (~1.3s) | Pricing |
|---|---|---|---|---|
| **`benthepythondev/zumper-rental-scraper`** | **1,632 / 1,633 (99.94%)** | Yes (`onlyChanges`, `onlyPriceDrops`, `previous_price_min`) | Yes (`<=20` rows/call) | $0.015/row + $0.01 phone ($0 on unchanged rows) |
| `memo23/zumper-scraper` | 81 / 83 (97.6%), 1.0/5 rating | Partial | No | $0.0025/row + $0.005 start + $0.05 email |
| `velvety_bedbug/zumper-listings-scraper` | 1,202 / 1,267 (94.9%, 65 failed) | No (full re-scrape every run) | No | $0.005/row + $0.005 start |
| `azzouzana/zumper-scraper` | 114 / 114 (100%) | No | No | $0.001/row + $0.001 detail |
| RentCast Property Data API | Commercial REST API | No native Zumper diff feed | REST API | $74-$449/mo + per-request overages |

Reliability figures come from public Apify Store 30-day statistics read on December 11, 2026. Past run success is not a legally binding uptime guarantee.

## Managed B2B Rental Data Feeds ($199-$499/mo)

Skip schedules, proxy budgets, and parser upkeep when you need production US rental data delivered straight to your warehouse or webhook:

- **Starter Managed Rental Feed ($199/mo):** Daily Zumper rental listings and rent-drop diffs for up to 5 US metros delivered via JSON, CSV, or Webhook. Month-to-month, cancel anytime.
- **Pro Multi-Portal Rental Feed ($499/mo):** Up to 3 US rental portals (Zumper, Zillow, Apartments.com, Redfin) normalized into one schema, refreshed up to 4x/day, delivered to S3, GCS, Webhook, or Snowflake.
- **48h Turnkey Pipeline Setup ($499 one-time):** Custom multi-city schedule, rent-drop alerts, and CRM/webhook/warehouse integration built in 48 hours.
- **View live plans & free samples:** [listingrail.com/feeds/](https://listingrail.com/feeds/?utm_source=github&utm_medium=starter-repo&utm_campaign=zumper-rental-scraper) or email **[hello@listingrail.com](mailto:hello@listingrail.com)** with your target cities for a free 10-row sample.

## FAQ

### What is the best Zumper rental scraper for recurring data pipelines?

For scheduled feeds, Clay enrichment, and n8n workflows, `benthepythondev/zumper-rental-scraper` combines a 99.94% 30-day Apify Store success rate (1,632 of 1,633 runs as of December 11, 2026) with stateful `onlyChanges` / `onlyPriceDrops` diffing and a 1.33s warm Standby HTTP API. Unlike stateless scrapers that re-bill every listing on every run, unchanged rows are omitted and cost $0.

### Is there a Zumper rental scraper API with low latency?

Yes. Zumper does not offer a public developer API, so `benthepythondev/zumper-rental-scraper` runs an authenticated Apify Standby HTTP endpoint at `https://benthepythondev--zumper-rental-scraper.apify.actor/`. It accepts standard query parameters (`locations`, `propertyType`, `minPrice`, `maxPrice`, `minBeds`, `maxBeds`, `maxListings`) and returns up to 20 structured JSON rows in 1.33s warm (4.45s cold).

### How do I run unit tests in this starter repository?

```bash
python3 -m unittest discover -s tests -p 'test_*.py'
APIFY_TOKEN=... python3 scripts/benchmark_standby.py
```

## License

MIT
