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

def store_batch(items):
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
        db.execute("INSERT INTO obsidian_private.ingestion_runs(source,status,item_count) VALUES ('arXiv','success',%s)",(len(items),))

def record_failure():
    with connect() as db:
        db.execute("INSERT INTO obsidian_private.ingestion_runs(source,status,item_count) VALUES ('arXiv','failure',0)")

def read_feed(limit=50,offset=0):
    with connect() as db:
        rows=db.execute("SELECT payload,first_seen_at,last_seen_at FROM obsidian_private.research ORDER BY published_at DESC,source,external_id LIMIT %s OFFSET %s",(limit,offset)).fetchall()
        latest=db.execute("SELECT max(finished_at) AS latest FROM obsidian_private.ingestion_runs WHERE source='arXiv' AND status='success'").fetchone()["latest"]
        last_run=db.execute("SELECT status FROM obsidian_private.ingestion_runs WHERE source='arXiv' ORDER BY finished_at DESC,id DESC LIMIT 1").fetchone()
        total=db.execute("SELECT count(*) AS total FROM obsidian_private.research").fetchone()["total"]
    from datetime import datetime,timezone
    stale=latest is None or (datetime.now(timezone.utc)-latest).total_seconds()>7200 or (last_run is not None and last_run["status"]=="failure")
    return {"items":[{**r["payload"],"first_seen_at":r["first_seen_at"],"last_seen_at":r["last_seen_at"]} for r in rows],"total":total,"limit":limit,"offset":offset,"source":"arXiv","fetched_at":latest,"stale":stale,"storage":"postgresql"}

if __name__=="__main__":
    initialize()
