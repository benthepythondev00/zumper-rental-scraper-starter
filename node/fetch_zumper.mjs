#!/usr/bin/env node
/**
 * Zero-dependency Node.js 18+ starter for Zumper Rental Scraper (Standby HTTP + Monitor).
 *
 * Usage:
 *   export APIFY_TOKEN="apify_api_..."
 *   node node/fetch_zumper.mjs --mode standby --locations austin-tx --max-listings 5
 *   node node/fetch_zumper.mjs --mode monitor --locations austin-tx,denver-co --monitor-id sunbelt-drops --only-price-drops
 */

export const STANDBY_URL = 'https://benthepythondev--zumper-rental-scraper.apify.actor/';
export const RUN_SYNC_URL =
	'https://api.apify.com/v2/acts/benthepythondev~zumper-rental-scraper/run-sync-get-dataset-items';

export function parseArgs(argv) {
	const out = {
		mode: 'standby',
		locations: 'austin-tx',
		urls: '',
		propertyType: 'apartments-for-rent',
		maxListings: 5,
		maxPrice: undefined,
		minBeds: undefined,
		includePhotos: false,
		onlyPriceDrops: false,
		monitorId: 'zumper-starter-monitor',
		firstRun: 'seedOnly',
		maxCharge: 0.5,
	};
	for (let i = 0; i < argv.length; i++) {
		const flag = argv[i];
		if (flag === '--mode') out.mode = argv[++i];
		else if (flag === '--locations') out.locations = argv[++i];
		else if (flag === '--urls') out.urls = argv[++i];
		else if (flag === '--property-type') out.propertyType = argv[++i];
		else if (flag === '--max-listings') out.maxListings = Number(argv[++i]);
		else if (flag === '--max-price') out.maxPrice = Number(argv[++i]);
		else if (flag === '--min-beds') out.minBeds = Number(argv[++i]);
		else if (flag === '--include-photos') out.includePhotos = true;
		else if (flag === '--only-price-drops') out.onlyPriceDrops = true;
		else if (flag === '--monitor-id') out.monitorId = argv[++i];
		else if (flag === '--first-run') out.firstRun = argv[++i];
		else if (flag === '--max-charge') out.maxCharge = Number(argv[++i]);
	}
	return out;
}

export function buildRequest(opts) {
	if (opts.mode === 'standby') {
		const url = new URL(STANDBY_URL);
		url.searchParams.set('locations', opts.locations || 'austin-tx');
		url.searchParams.set('propertyType', opts.propertyType || 'apartments-for-rent');
		url.searchParams.set('maxListings', String(Math.min(Math.max(Math.trunc(opts.maxListings || 5), 1), 20)));
		url.searchParams.set('includePhotos', String(Boolean(opts.includePhotos)));
		if (Number.isFinite(opts.maxPrice)) url.searchParams.set('maxPrice', String(opts.maxPrice));
		if (Number.isFinite(opts.minBeds)) url.searchParams.set('minBeds', String(opts.minBeds));
		return { method: 'GET', url: url.toString(), body: undefined };
	}

	const url = new URL(RUN_SYNC_URL);
	url.searchParams.set('memory', '512');
	url.searchParams.set('timeout', '240');
	url.searchParams.set('maxTotalChargeUsd', String(Math.max(0.01, Number(opts.maxCharge || 0.5)).toFixed(4)));

	if (opts.mode === 'direct') {
		const listingUrls = (opts.urls || '')
			.split(',')
			.map((s) => s.trim())
			.filter(Boolean);
		return {
			method: 'POST',
			url: url.toString(),
			body: {
				mode: 'direct_urls',
				listingUrls,
				maxListings: Math.max(1, Math.trunc(opts.maxListings || listingUrls.length || 1)),
				includePhotos: Boolean(opts.includePhotos),
				useApifyProxy: true,
			},
		};
	}

	const locations = (opts.locations || 'austin-tx')
		.split(',')
		.map((s) => s.trim())
		.filter(Boolean);
	const body = {
		mode: 'search',
		locations,
		propertyType: opts.propertyType || 'apartments-for-rent',
		maxListings: Math.max(1, Math.trunc(opts.maxListings || 25)),
		includePhotos: Boolean(opts.includePhotos),
		useApifyProxy: true,
		onlyChanges: true,
		onlyPriceDrops: Boolean(opts.onlyPriceDrops),
		monitorId: opts.monitorId || 'zumper-starter-monitor',
		firstRunMode: opts.firstRun === 'emitAll' ? 'emitAll' : 'seedOnly',
	};
	if (Number.isFinite(opts.maxPrice)) body.maxPrice = opts.maxPrice;
	if (Number.isFinite(opts.minBeds)) body.minBeds = opts.minBeds;
	return { method: 'POST', url: url.toString(), body };
}

async function main() {
	const token = (process.env.APIFY_TOKEN || '').trim();
	if (!token) {
		console.error('Error: set APIFY_TOKEN in your environment first.');
		process.exit(2);
	}
	const opts = parseArgs(process.argv.slice(2));
	const req = buildRequest(opts);
	const headers = {
		Authorization: `Bearer ${token}`,
		Accept: 'application/json',
	};
	if (req.body) headers['Content-Type'] = 'application/json';
	const t0 = performance.now();
	const res = await fetch(req.url, {
		method: req.method,
		headers,
		body: req.body ? JSON.stringify(req.body) : undefined,
	});
	const elapsed = ((performance.now() - t0) / 1000).toFixed(2);
	if (!res.ok) {
		console.error(`HTTP ${res.status}: ${(await res.text()).slice(0, 400)}`);
		process.exit(1);
	}
	const rows = await res.json();
	console.error(`# HTTP ${res.status} | ${Array.isArray(rows) ? rows.length : 1} rows | ${elapsed}s`);
	console.log(JSON.stringify(rows, null, 2));
}

if (import.meta.url === `file://${process.argv[1]}`) {
	main().catch((err) => {
		console.error(err.message);
		process.exit(1);
	});
}
