# OBSIDIAN

Cryptographic intelligence for digital assets.

## Local development

Frontend: `cd apps/web && npm install && npm run dev` (Node 22).

Backend: `cd apps/api && python -m venv .venv && source .venv/bin/activate && pip install -r requirements.txt && uvicorn main:app --reload`.

The frontend is a development terminal. The Bitcoin scanner uses public Esplora data and is not a security guarantee. Never enter private keys or seed phrases. Global exposure metrics, authentication, and automated research ingestion are not implemented yet.
