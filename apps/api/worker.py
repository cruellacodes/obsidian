"""Independent ingestion worker; schedule one instance per deployment."""
import asyncio
import argparse
import logging
from sources import SOURCES, fetch_source
import storage
import market

logging.basicConfig(level=logging.INFO,format="%(asctime)s %(levelname)s %(message)s")
log=logging.getLogger("obsidian.worker")

async def ingest_source(source):
    try:
        items=await fetch_source(source)
        await asyncio.to_thread(storage.store_batch,items,source)
        log.info("Stored %d records from %s",len(items),source)
        return True
    except Exception as exc:
        log.error("Ingestion failed for %s: %s",source,type(exc).__name__)
        try: await asyncio.to_thread(storage.record_failure,source)
        except Exception as db_error: log.error("Could not record failure: %s",type(db_error).__name__)
        return False

async def ingest_market(product):
    try:
        rows=await market.fetch_candles(product)
        await asyncio.to_thread(market.save_candles,rows)
        log.info("Stored %d candles for %s",len(rows),product)
        return True
    except Exception as exc:
        log.error("Market ingestion failed for %s: %s",product,type(exc).__name__)
        return False

async def ingest():
    results=await asyncio.gather(*(ingest_source(source) for source in SOURCES),*(ingest_market(p) for p in market.PRODUCTS))
    return all(results)

async def run(once,interval):
    if not storage.configured(): raise SystemExit("DATABASE_URL is required")
    while True:
        success=await ingest()
        if once: return 0 if success else 1
        await asyncio.sleep(interval if success else min(interval,900))

if __name__=="__main__":
    parser=argparse.ArgumentParser()
    parser.add_argument("--once",action="store_true")
    parser.add_argument("--interval",type=int,default=1800)
    args=parser.parse_args()
    if args.interval<900: parser.error("interval must be at least 900 seconds")
    raise SystemExit(asyncio.run(run(args.once,args.interval)))
