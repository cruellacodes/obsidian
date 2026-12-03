from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel, Field
import httpx
import asyncio
import psycopg
import storage
import market
from hardening import install_security
from fastapi import Query, Depends
from uuid import UUID
from identity import current_user
import watchlists
import os
import re
import xml.etree.ElementTree as ET
from datetime import datetime, timezone
from bitcoin import decode_address
from intelligence import research_feed
from events import assess

app = FastAPI(title="Obsidian Intelligence", version="0.6.0")
app.add_middleware(CORSMiddleware, allow_origins=os.getenv("ALLOWED_ORIGINS","http://localhost:3000").split(","), allow_methods=["GET","POST","DELETE"], allow_headers=["Content-Type","Authorization"])
install_security(app)
ESPLORA = "https://blockstream.info/api"

class ScanRequest(BaseModel):
    address: str = Field(min_length=14, max_length=90)

def classify(script: str, spent: int) -> tuple[str,str]:
    if re.fullmatch(r"5120[0-9a-f]{64}",script):
        return "P2TR / Taproot","Public output key exposed"
    if re.fullmatch(r"0014[0-9a-f]{40}",script) or re.fullmatch(r"76a914[0-9a-f]{40}88ac",script):
        return ("P2WPKH" if script.startswith("0014") else "P2PKH", "Previous spends detected; public key likely revealed" if spent else "No confirmed spend detected; public key exposure unknown")
    if re.fullmatch(r"0020[0-9a-f]{64}",script) or re.fullmatch(r"a914[0-9a-f]{40}87",script):
        return "Script hash","Requires redeem/witness script analysis"
    return "Unknown","Insufficient evidence"

@app.get("/health")
def health():
    return {"status":"ok"}

@app.post("/v1/scan")
async def scan(body: ScanRequest):
    try:
        address,script=decode_address(body.address.strip())
    except ValueError:
        raise HTTPException(422,"Enter a valid public Bitcoin mainnet address.")
    try:
        async with httpx.AsyncClient(timeout=12) as client:
            response=await client.get(f"{ESPLORA}/address/{address}")
            response.raise_for_status()
            info=response.json()
        stats=info["chain_stats"]
        mempool=info["mempool_stats"]
        spent=stats["spent_txo_count"]
        pending=mempool["spent_txo_count"]
        balance=stats["funded_txo_sum"]-stats["spent_txo_sum"]
        kind,exposure=classify(script,spent)
        if pending and not spent and kind in ("P2WPKH","P2PKH"):
            exposure="Unconfirmed spend detected; public key likely revealed"
        return {"address":address,"address_type":kind,"exposure":exposure,"confirmed_spent_outputs":spent,"unconfirmed_spent_outputs":pending,"confirmed_balance_sats":balance,"source":"Blockstream Esplora","observed_at":datetime.now(timezone.utc).isoformat(),"methodology_version":"0.2","limitation":"Address-level evidence only. No cross-address key history, script execution audit or proof of quantum safety. Public address is sent to Blockstream."}
    except (httpx.HTTPError,KeyError,ValueError,TypeError):
        raise HTTPException(503,"Blockchain data provider unavailable or returned unexpected data.")

@app.get("/v1/intelligence")
async def intelligence(limit: int=Query(50,ge=1,le=100), offset: int=Query(0,ge=0,le=10000)):
    if storage.configured():
        try: return await asyncio.to_thread(storage.read_feed,limit,offset)
        except psycopg.Error: raise HTTPException(503,"Intelligence storage unavailable.")
    try:
        feed=await research_feed()
        return {**feed,"items":[{**item,"assessment":assess(item)} for item in feed["items"][offset:offset+limit]],"storage":"memory","total":len(feed["items"])}
    except (httpx.HTTPError,ET.ParseError):
        raise HTTPException(503,"Research source unavailable.")

@app.get("/ready")
async def ready():
    if not storage.configured(): return {"status":"development","storage":"memory"}
    try:
        await asyncio.to_thread(storage.read_feed,1,0)
        return {"status":"ready","storage":"postgresql"}
    except psycopg.Error: raise HTTPException(503,"Intelligence storage unavailable.")

@app.get("/v1/protocols")
async def protocols():
    # Explicit reference catalog, not a live consensus status oracle.
    return {"items":[{"network":"Bitcoin","proposal":"BIP-360","source":"https://bips.dev/360/","scope":"Pay-to-Merkle-Root"},{"network":"Bitcoin","proposal":"BIP-361","source":"https://bips.dev/361/","scope":"Post-quantum migration and legacy signature sunset"}],"status":"reference_only","limitation":"Proposal inclusion does not imply activation."}

@app.get("/v1/markets/{product}")
async def market_history(product: str,limit: int=Query(168,ge=1,le=720)):
    if product not in market.PRODUCTS: raise HTTPException(404,"Unknown product")
    if not storage.configured(): raise HTTPException(503,"Market storage not configured")
    try: return await asyncio.to_thread(market.history,product,limit)
    except psycopg.Error: raise HTTPException(503,"Market storage unavailable")

@app.get("/v1/market-reaction")
async def market_reaction(event_at: datetime,hours: int=Query(24,ge=1,le=168)):
    if event_at.tzinfo is None: raise HTTPException(422,"Timezone required")
    if not storage.configured(): raise HTTPException(503,"Market storage not configured")
    try: return await asyncio.to_thread(market.event_returns,event_at,hours)
    except psycopg.Error: raise HTTPException(503,"Market storage unavailable")

class WatchlistRequest(ScanRequest):
    label: str = Field(default="",max_length=100)

def validated_address(address):
    try: return decode_address(address.strip())[0]
    except ValueError: raise HTTPException(422,"Enter a valid public Bitcoin mainnet address.")

@app.get("/v1/me/watchlist")
async def get_watchlist(user_id: UUID=Depends(current_user)):
    if not storage.configured(): raise HTTPException(503,"Watchlist storage not configured")
    try: return {"items":await asyncio.to_thread(watchlists.list_wallets,user_id)}
    except psycopg.Error: raise HTTPException(503,"Watchlist storage unavailable")

@app.post("/v1/me/watchlist")
async def add_watchlist(body: WatchlistRequest,user_id: UUID=Depends(current_user)):
    if not storage.configured(): raise HTTPException(503,"Watchlist storage not configured")
    address=validated_address(body.address)
    try: return await asyncio.to_thread(watchlists.save_wallet,user_id,address,body.label.strip())
    except watchlists.QuotaExceeded: raise HTTPException(409,"Watchlist limit reached")
    except psycopg.Error: raise HTTPException(503,"Watchlist storage unavailable")

@app.delete("/v1/me/watchlist/{address}")
async def remove_watchlist(address: str,user_id: UUID=Depends(current_user)):
    if not storage.configured(): raise HTTPException(503,"Watchlist storage not configured")
    address=validated_address(address)
    try:
        if not await asyncio.to_thread(watchlists.delete_wallet,user_id,address):
            raise HTTPException(404,"Wallet not found")
        return {"deleted":True}
    except psycopg.Error: raise HTTPException(503,"Watchlist storage unavailable")
