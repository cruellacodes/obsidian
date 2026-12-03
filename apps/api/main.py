from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel, Field
import httpx
import os
import re
from datetime import datetime, timezone

app = FastAPI(title="Obsidian Intelligence", version="0.1.0")
app.add_middleware(CORSMiddleware, allow_origins=os.getenv("ALLOWED_ORIGINS","http://localhost:3000").split(","), allow_methods=["GET","POST"], allow_headers=["Content-Type"])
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
    address = body.address.strip()
    if not re.fullmatch(r"(?:[13][1-9A-HJ-NP-Za-km-z]{25,34}|bc1[ac-hj-np-z02-9]{11,87})", address):
        raise HTTPException(422,"Enter a public Bitcoin mainnet address only.")
    try:
        async with httpx.AsyncClient(timeout=12) as client:
            response = await client.get(f"{ESPLORA}/address/{address}")
            if response.status_code == 400 or response.status_code == 404:
                raise HTTPException(422,"Address rejected by Bitcoin data provider.")
            response.raise_for_status()
            info = response.json()
            txs = await client.get(f"{ESPLORA}/address/{address}/txs")
            txs.raise_for_status()
            outputs = [o["scriptpubkey"] for tx in txs.json() for o in tx.get("vout",[]) if o.get("scriptpubkey_address")==address]
            stats = info["chain_stats"]
            kind, exposure = classify(outputs[0] if outputs else "",stats["spent_txo_count"])
            return {"address":address,"address_type":kind,"exposure":exposure,"confirmed_spent_outputs":stats["spent_txo_count"],"confirmed_balance_sats":stats["funded_txo_sum"]-stats["spent_txo_sum"],"source":"Blockstream Esplora","observed_at":datetime.now(timezone.utc).isoformat(),"limitation":"Address-level heuristic only. Not a complete key-history audit or proof of quantum safety."}
    except (httpx.HTTPError, KeyError, ValueError, TypeError):
        raise HTTPException(503,"Blockchain data provider unavailable or returned unexpected data.")
