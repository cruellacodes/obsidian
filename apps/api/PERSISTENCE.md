# Persistence and ingestion

Local development (from repository root):
```sh
docker compose up -d --wait db
cd apps/api
source .venv/bin/activate
pip install -r requirements.txt
export DATABASE_URL='postgresql://obsidian:local-dev-only@localhost:5434/obsidian'
python -m storage
python -m worker --once
uvicorn main:app --reload
```
In a separate terminal with the same DATABASE_URL and virtualenv, run `python -m worker` for ingestion every 30 minutes. This process must be deployed separately; it does not run merely because the API is running. The API still supports development without DATABASE_URL.

For dedicated Supabase PostgreSQL use the server-only direct or session pooler connection string with TLS certificate verification (sslmode=verify-full and provider CA). Initialize with an owner account, then provision a restricted runtime role with schema usage and only required table/sequence privileges and explicit RLS policies before production. Do not expose obsidian_private via the Data API. Do not use existing unrelated project databases. No hosted database has been provisioned.

Research items are deduplicated by source and version-independent ID; newer versions win. Stored material is discovery, not verified security intelligence. The worker currently retrieves the latest 20 items per poll; historical backfill and multi-source coverage are pending. A stale indicator tracks failed or overdue ingestion. Local docker credentials are development-only.
