# Clay HTTP API Enrichment Guide: Zumper Rental Scraper

Enrich Clay tables of target US cities or Zumper property URLs with live asking rents, bedroom/bathroom ranges, leasing phone numbers, agent and brokerage names, amenities, and a 0-100 `lead_score` using the [Zumper Rental Scraper](https://apify.com/benthepythondev/zumper-rental-scraper) Standby HTTP API.

## Why Standby HTTP mode fits Clay

Clay's HTTP API column executes row-by-row with tight per-request timeouts. Calling the Actor's Standby endpoint (`https://benthepythondev--zumper-rental-scraper.apify.actor/`) returns live Zumper JSON directly in **1.33 seconds warm** (4.45 seconds cold, measured December 11, 2026) instead of waiting on an async Actor run queue. Invalid queries and 404/502/504 responses charge **$0**.

## Step 1: Create your Clay HTTP API Header Account

1. Copy your Apify API token from [console.apify.com/settings/integrations](https://console.apify.com/settings/integrations).
2. In Clay, open **Settings > Connections > Add Connection** and select **HTTP API (Headers)**.
3. Add header `Authorization` with value `Bearer <YOUR_APIFY_API_TOKEN>`.

## Step 2: Add an HTTP API Enrichment Column (City Search)

1. Import a table with columns `city_slug` (for example `austin-tx`, `denver-co`, `miami-fl`), `property_type` (`apartments-for-rent`), `max_price` (`3000`), and `min_beds` (`1`).
2. Click **Add enrichment > HTTP API > HTTP API enrichment**.
3. Configure using `templates/clay-zumper-enrichment.json` (`standbyCitySearch`):
   - **Method:** `GET`
   - **Endpoint:** `https://benthepythondev--zumper-rental-scraper.apify.actor/`
   - **Query String:**
     - `locations` = `@city_slug`
     - `propertyType` = `@property_type`
     - `maxPrice` = `@max_price`
     - `minBeds` = `@min_beds`
     - `maxListings` = `5`
     - `includePhotos` = `false`
   - **Account:** Select your Apify HTTP API (Headers) connection.
   - **Remove Empty Fields:** Enabled.
4. Click **Save and run on 10 rows**.

## Step 3: Map Response Field Paths to Columns

Use dot notation in Clay's **Field Paths to Return** (or expand all returned properties into a child table using Clay's **Write to Other Table** action):

| Clay column | Field Path | Example value (Dec 11, 2026) |
|---|---|---|
| Property Name | `0.name` | `Mueller Flats Apartments` |
| Address | `0.address` | `1071 Clayton Ln, Austin, TX 78723` |
| Min Rent (USD/mo) | `0.price_min` | `943` |
| Max Rent (USD/mo) | `0.price_max` | `1694` |
| Beds Min | `0.beds_min` | `1` |
| Baths Min | `0.baths_min` | `1` |
| Leasing Phone | `0.phone` | `(512) 910-7769` |
| Agent Name | `0.agent_name` | `Mueller Flats Apartments` |
| Brokerage | `0.brokerage_name` | `null` |
| Lead Score | `0.lead_score` | `72` |
| Zumper URL | `0.url` | `https://www.zumper.com/apartment-buildings/p11626/mueller-flats-apartments-windsor-park-austin-tx` |
| Freshness Timestamp | `0.scraped_at` | `2026-12-11T00:09:51.395394+00:00` |

## Enriching Specific Zumper URLs in Clay

If your table already contains a `zumper_url` column, use the `directUrlEnrichment` preset in `templates/clay-zumper-enrichment.json`:
- **Method:** `POST`
- **Endpoint:** `https://api.apify.com/v2/acts/benthepythondev~zumper-rental-scraper/run-sync-get-dataset-items?memory=512&timeout=60&maxTotalChargeUsd=0.10`
- **Body:** `{"mode":"direct_urls","listingUrls":["@zumper_url"],"maxListings":1,"includePhotos":false,"useApifyProxy":true}`

## Need Daily Multi-City Feeds Without Managing Clay Credits?

Upgrade to a **Managed B2B Rental Data Feed ($199-$499/mo)** for automated daily Zumper (Starter, $199/mo) or multi-portal Zumper + Zillow + Apartments.com + Redfin (Pro, $499/mo) diffs delivered directly to Webhook, CSV, JSON, S3, or Snowflake. Month-to-month, cancel anytime. See [listingrail.com/feeds/](https://listingrail.com/feeds/?utm_source=clay&utm_medium=guide&utm_campaign=zumper-rental-scraper) or email `hello@listingrail.com` for a free 10-row sample.
