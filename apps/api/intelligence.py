"""Source-grounded discovery, deliberately not automated threat verification."""
import asyncio
import time
import xml.etree.ElementTree as ET
import httpx
from datetime import datetime, timezone

NS={"a":"http://www.w3.org/2005/Atom"}
_lock=asyncio.Lock()
_cache=None
_cached_at=0.0

def parse_feed(xml: str) -> list[dict]:
    root=ET.fromstring(xml)
    items=[]
    for entry in root.findall("a:entry",NS):
        def field(name):
            return " ".join((entry.findtext("a:"+name,default="",namespaces=NS)).split())
        identifier=field("id")
        if not identifier.startswith(("https://arxiv.org/abs/","http://arxiv.org/abs/")):
            continue
        items.append({"id":identifier.rsplit("/",1)[-1],"title":field("title"),"abstract":field("summary"),"published_at":field("published"),"updated_at":field("updated"),"url":identifier.replace("http://","https://",1),"source":"arXiv","verification":"unreviewed discovery","practical_attack_confirmed":None})
    return items

async def research_feed():
    global _cache,_cached_at
    async with _lock:
        if _cache is not None and time.monotonic()-_cached_at<900:
            return _cache
        query='(all:"post-quantum" OR all:"quantum attack" OR all:"Shor algorithm") AND (cat:cs.CR OR cat:quant-ph)'
        try:
            async with httpx.AsyncClient(timeout=15) as client:
                response=await client.get("https://export.arxiv.org/api/query",params={"search_query":query,"sortBy":"submittedDate","sortOrder":"descending","max_results":20},headers={"User-Agent":"ObsidianResearch/0.2"})
                response.raise_for_status()
            items=parse_feed(response.text)
            _cache={"items":items,"source":"arXiv","fetched_at":datetime.now(timezone.utc).isoformat(),"stale":False}
            _cached_at=time.monotonic()
            return _cache
        except (httpx.HTTPError,ET.ParseError):
            if _cache is not None: return {**_cache,"stale":True}
            raise
