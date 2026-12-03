"""Independent ingestion worker; schedule one instance per deployment."""
import asyncio
import argparse
import logging
from intelligence import research_feed
import storage

logging.basicConfig(level=logging.INFO,format="%(asctime)s %(levelname)s %(message)s")
log=logging.getLogger("obsidian.worker")

async def ingest():
    try:
        feed=await research_feed()
        if feed["stale"]: raise RuntimeError("Upstream returned stale data")
        await asyncio.to_thread(storage.store_batch,feed["items"])
        log.info("Stored %d research records",len(feed["items"]))
        return True
    except Exception as exc:
        # Never log connection strings or provider response bodies.
        log.error("Ingestion failed: %s",type(exc).__name__)
        try: await asyncio.to_thread(storage.record_failure)
        except Exception as db_error: log.error("Could not record failure: %s",type(db_error).__name__)
        return False

async def run(once,interval):
    if not storage.configured(): raise SystemExit("DATABASE_URL is required")
    while True:
        success=await ingest()
        if once: return 0 if success else 1
        await asyncio.sleep(interval if success else min(interval,300))

if __name__=="__main__":
    parser=argparse.ArgumentParser()
    parser.add_argument("--once",action="store_true")
    parser.add_argument("--interval",type=int,default=1800)
    args=parser.parse_args()
    if args.interval<900: parser.error("interval must be at least 900 seconds")
    raise SystemExit(asyncio.run(run(args.once,args.interval)))
