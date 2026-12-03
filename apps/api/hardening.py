"""Bounded request concurrency and privacy-preserving response headers.
Per-process limits are defense in depth, not a distributed edge rate limiter.
"""
import asyncio
import os
from starlette.responses import JSONResponse

def install_security(app):
    slots=asyncio.Semaphore(32)
    @app.middleware("http")
    async def guard(request,call_next):
        if request.method=="POST":
            try:
                size=int(request.headers.get("content-length","-1"))
            except ValueError:
                return JSONResponse({"detail":"Invalid content length"},400)
            if size<0: return JSONResponse({"detail":"Content-Length required"},411)
            if size>4096: return JSONResponse({"detail":"Request too large"},413)
        try:
            await asyncio.wait_for(slots.acquire(),timeout=.1)
        except TimeoutError:
            return JSONResponse({"detail":"Service busy"},503,headers={"Retry-After":"1"})
        try:
            response=await call_next(request)
        finally:
            slots.release()
        response.headers["X-Content-Type-Options"]="nosniff"
        response.headers["Referrer-Policy"]="no-referrer"
        response.headers["Cache-Control"]="no-store"
        return response
