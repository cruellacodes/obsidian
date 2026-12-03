# Intelligence v0.4

The worker collects arXiv research and public Bitcoin BIP commit history for BIP-360/361. Each source succeeds or fails independently. Database-backed feed exposes per-source freshness and deterministic topic evidence. A repository commit is activity, not evidence that a protocol upgrade was activated. Keyword matches are not verified attacks; severity and practical attack confirmation remain null. No AI or autonomous publication yet.

Run the existing storage and worker commands in PERSISTENCE.md. No schema changes required. The in-memory development API continues to fetch only arXiv. CI now runs the database integration test against an isolated PostgreSQL service. The adapters fetch recent records only; historical backfill, additional sources (NIST, IACR, CISA), editorial verification and market data are pending.
