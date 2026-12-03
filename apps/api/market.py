"""USD spot candles from Coinbase Exchange; no causal claims."""
import math
from datetime import datetime,timezone,timedelta
import httpx
import storage

PRODUCTS=("BTC-USD","ETH-USD","SOL-USD")
GRANULARITY=3600

def normalize_candles(product,rows,now=None):
    if product not in PRODUCTS or not isinstance(rows,list): raise ValueError("Invalid market response")
    now=now or datetime.now(timezone.utc)
    result=[]
    for row in rows:
        if len(row)!=6: raise ValueError("Invalid candle shape")
        timestamp,low,high,opening,close,volume=row
        if not isinstance(timestamp,int) or timestamp%GRANULARITY: raise ValueError("Invalid candle time")
        if not all(isinstance(v,(int,float)) and math.isfinite(v) for v in (low,high,opening,close,volume)): raise ValueError("Invalid candle value")
        if low<=0 or not low<=opening<=high or not low<=close<=high or volume<0: raise ValueError("Invalid OHLCV")
        start=datetime.fromtimestamp(timestamp,timezone.utc)
        if start+timedelta(seconds=GRANULARITY)>now: continue
        result.append((product,start,opening,high,low,close,volume))
    return sorted(result,key=lambda r:r[1])

async def fetch_candles(product):
    if product not in PRODUCTS: raise ValueError("Unsupported product")
    async with httpx.AsyncClient(timeout=15) as client:
        r=await client.get("https://api.exchange.coinbase.com/products/"+product+"/candles",params={"granularity":GRANULARITY},headers={"User-Agent":"Obsidian/0.5"})
        r.raise_for_status()
        return normalize_candles(product,r.json())

def save_candles(rows):
    with storage.connect() as db:
        with db.cursor() as cur:
            cur.executemany("""INSERT INTO obsidian_private.candles(product,started_at,opening,high,low,closing,volume)
            VALUES (%s,%s,%s,%s,%s,%s,%s) ON CONFLICT(product,started_at) DO UPDATE SET
            opening=excluded.opening,high=excluded.high,low=excluded.low,closing=excluded.closing,volume=excluded.volume""",rows)

def history(product,limit):
    with storage.connect() as db:
        rows=db.execute("""SELECT started_at,opening,high,low,closing,volume FROM obsidian_private.candles
        WHERE product=%s ORDER BY started_at DESC LIMIT %s""",(product,limit)).fetchall()
    return {"product":product,"source":"Coinbase Exchange","granularity_seconds":GRANULARITY,"items":list(reversed(rows)),
            "stale":not rows or datetime.now(timezone.utc)-rows[0]["started_at"]>timedelta(hours=3)}

def window_return(rows,event_at,hours):
    # Candle starts are UTC; use only completed candles and exact boundary buckets.
    bucket=event_at.astimezone(timezone.utc).replace(minute=0,second=0,microsecond=0)
    before=bucket-timedelta(hours=1)
    after=bucket+timedelta(hours=hours-1)
    values={r["started_at"]:float(r["closing"]) for r in rows}
    expected=[before+timedelta(hours=i) for i in range(hours+1)]
    if not all(t in values for t in expected): return None
    if values[before]<=0: return None
    return (values[after]/values[before]-1)*100

def event_returns(event_at,hours):
    bucket=event_at.astimezone(timezone.utc).replace(minute=0,second=0,microsecond=0)
    with storage.connect() as db:
        rows=db.execute("""SELECT product,started_at,closing FROM obsidian_private.candles
            WHERE started_at BETWEEN %s AND %s ORDER BY started_at""",(bucket-timedelta(hours=1),bucket+timedelta(hours=hours-1))).fetchall()
    results={p:window_return([r for r in rows if r["product"]==p],event_at,hours) for p in PRODUCTS}
    benchmark=results["BTC-USD"]
    return {"event_at":event_at,"window_hours":hours,"source":"Coinbase Exchange","returns_pct":results,
            "btc_relative_percentage_points":{p:None if v is None or benchmark is None else v-benchmark for p,v in results.items()},
            "methodology":"UTC hourly candle closes; baseline immediately before event hour; end at event hour plus window; gaps yield null. Not causal attribution."}
