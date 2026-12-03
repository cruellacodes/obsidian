# Production release gates

Status: NOT approved for public production.

Implemented: read-only Bitcoin address exposure, research and BIP discovery, persistent storage, topic evidence, Coinbase hourly market candles, descriptive event returns, bounded API concurrency, non-root API image.

Required before release:
- Dedicated database, migration owner and least-privilege API/worker roles with explicit RLS policies; TLS; backups and restore rehearsal.
- Authenticate users and authorize every private resource; persistent watchlists; distributed rate limiting and quotas at trusted edge; privacy review.
- Complete CI including PostgreSQL integration, API contract tests, browser E2E, vulnerability and dependency scans with locked dependencies, image build and load testing.
- Verify actual upstream provider contracts, data licensing, retention, backfill, and source freshness. Coinbase candles only, no equities yet.
- Deploy API and one worker to staging; execute live smoke tests; monitor latency, errors, ingestion gaps, DB saturation and provider quota.
- Connect frontend to real data, accessible loading/error/stale states; no simulated indicators.
- Editorial verification workflow before publishing attack claims; independent cryptographic review of methodology.
- Incident response, rollback, secrets rotation, support and privacy disclosures, billing and subscription controls if monetized.

Development image: docker build -t obsidian-api apps/api. Worker command: python -m worker. Initialize schema separately with python -m storage. Existing installations must rerun schema initialization for candle table. No production service is provisioned by this commit.
