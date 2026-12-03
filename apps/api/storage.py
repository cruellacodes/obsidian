"""Server-side PostgreSQL persistence. Credentials never enter the frontend."""
import os
import re
from pathlib import Path
import psycopg
from psycopg.types.json import Jsonb
from psycopg.rows import dict_row

def configured():
    return bool(os.getenv("DATABASE_URL"))

def connect():
    return psycopg.connect(os.environ["DATABASE_URL"],connect_timeout=5,options="-c statement_timeout=10000",row_factory=dict_row)

def initialize():
    with connect() as db:
        db.execute(Path(__file__).with_name("schema.sql").read_text())

def canonical_id(source, identifier):
    if source=="arXiv":
        return re.sub(r"v\d+$","",identifier)
    return identifier

def store_batch(items,source='arXiv'):
    if any(item['source']!=source for item in items): raise ValueError('Mixed source batch')
    with connect() as db:
        for item in items:
            db.execute("""
                INSERT INTO obsidian_private.research (source, external_id, title, published_at, updated_at, payload)
                VALUES (%s,%s,%s,%s,%s,%s)
                ON CONFLICT (source,external_id) DO UPDATE SET
                    title=CASE WHEN excluded.updated_at >= research.updated_at THEN excluded.title ELSE research.title END,
                    payload=CASE WHEN excluded.updated_at >= research.updated_at THEN excluded.payload ELSE research.payload END,
                    updated_at=greatest(excluded.updated_at,research.updated_at),
                    last_seen_at=now()
                """,(item["source"],canonical_id(item["source"],item["id"]),item["title"],item["published_at"],item["updated_at"],Jsonb(item)))
        db.execute("INSERT INTO obsidian_private.ingestion_runs(source,status,item_count) VALUES (%s,'success',%s)",(source,len(items)))

def record_failure(source='arXiv'):
    with connect() as db:
        db.execute("INSERT INTO obsidian_private.ingestion_runs(source,status,item_count) VALUES (%s,'failure',0)",(source,))

def read_feed(limit=50,offset=0):
    from sources import SOURCES
    from events import assess
    with connect() as db:
        rows=db.execute("SELECT payload,first_seen_at,last_seen_at FROM obsidian_private.research ORDER BY published_at DESC,source,external_id LIMIT %s OFFSET %s",(limit,offset)).fetchall()
        status={}
        from datetime import datetime,timezone
        for source in SOURCES:
            latest=db.execute("SELECT max(finished_at) AS latest FROM obsidian_private.ingestion_runs WHERE source=%s AND status='success'",(source,)).fetchone()["latest"]
            last=db.execute("SELECT status FROM obsidian_private.ingestion_runs WHERE source=%s ORDER BY finished_at DESC,id DESC LIMIT 1",(source,)).fetchone()
            status[source]={"last_success_at":latest,"stale":latest is None or (datetime.now(timezone.utc)-latest).total_seconds()>7200 or (last is not None and last["status"]=="failure")}
        total=db.execute("SELECT count(*) AS total FROM obsidian_private.research").fetchone()["total"]
    dates=[s["last_success_at"] for s in status.values() if s["last_success_at"] is not None]
    return {"items":[{**r["payload"],"assessment":assess(r["payload"]),"first_seen_at":r["first_seen_at"],"last_seen_at":r["last_seen_at"]} for r in rows],"total":total,"limit":limit,"offset":offset,"source":"multiple","sources":status,"fetched_at":max(dates) if dates else None,"stale":any(s["stale"] for s in status.values()),"storage":"postgresql"}

if __name__=="__main__":
    initialize()
