"""Fixed upstream sources; no user-controlled fetch URLs."""
import re
from datetime import datetime
import httpx
from intelligence import research_feed

SOURCES=("arXiv","Bitcoin BIPs")
BIP_PATHS=("bip-0360.mediawiki","bip-0361.mediawiki")
def normalize_commits(rows,path):
    if not isinstance(rows,list): raise ValueError("Unexpected GitHub response")
    result=[]
    for row in rows:
        sha=row["sha"]
        if not re.fullmatch(r"[a-f0-9]{40}",sha): raise ValueError("Invalid commit identifier")
        commit=row["commit"]
        date=commit["committer"]["date"]
        if datetime.fromisoformat(date.replace("Z","+00:00")).tzinfo is None: raise ValueError("Missing timezone")
        message=commit["message"]
        result.append({"id":sha,"source":"Bitcoin BIPs","title":message.splitlines()[0][:300] if message else "Repository update",
            "abstract":message[:4000],"published_at":date,"updated_at":date,
            "url":"https://github.com/bitcoin/bips/commit/"+sha,
            "proposal_paths":[path],"verification":"unreviewed discovery","practical_attack_confirmed":None})
    return result

async def fetch_source(source):
    if source=="arXiv":
        feed=await research_feed()
        if feed["stale"]: raise RuntimeError("Stale arXiv response")
        return feed["items"]
    if source!="Bitcoin BIPs": raise ValueError("Unknown source")
    merged={}
    async with httpx.AsyncClient(timeout=15,headers={"Accept":"application/vnd.github+json","User-Agent":"ObsidianResearch/0.4"}) as client:
        for path in BIP_PATHS:
            response=await client.get("https://api.github.com/repos/bitcoin/bips/commits",params={"path":path,"per_page":20})
            response.raise_for_status()
            for item in normalize_commits(response.json(),path):
                if item["id"] in merged:
                    merged[item["id"]]["proposal_paths"].extend(item["proposal_paths"])
                else: merged[item["id"]]=item
    return list(merged.values())
