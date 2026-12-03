# Backend v0.2

- POST /v1/scan validates mainnet Base58Check and Bech32/Bech32m addresses, derives script locally, queries confirmed and mempool address statistics from Esplora.
- GET /v1/intelligence discovers arXiv papers, caches in-process for 15 minutes, serves marked stale data on upstream failure.
- GET /v1/protocols exposes a reference catalog of Bitcoin proposals, not deployment status.
- GET /health is liveness only.

No keys required. No wallet custody. Public address requests are shared with Blockstream. No global risk ranking, cross-address key reuse analysis, persistent storage, editorial verification, rate limiting or authentication yet. Do not deploy publicly until those controls are in place.
