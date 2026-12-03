"""OIDC access-token introspection via a trusted userinfo endpoint.
Only configure a provider that validates access-token audience for this API.
"""
import os
from urllib.parse import urlsplit
from fastapi import Depends, HTTPException
from fastapi.security import HTTPBearer, HTTPAuthorizationCredentials
import httpx
from uuid import UUID

bearer=HTTPBearer(auto_error=False)

async def current_user(credentials: HTTPAuthorizationCredentials | None=Depends(bearer)):
    if credentials is None or len(credentials.credentials)>8192:
        raise HTTPException(401,"Authentication required",headers={"WWW-Authenticate":"Bearer"})
    endpoint=os.getenv("AUTH_USERINFO_URL","")
    api_key=os.getenv("AUTH_PROVIDER_KEY","")
    parsed=urlsplit(endpoint)
    if parsed.scheme!="https" or not parsed.hostname or parsed.username or parsed.password or parsed.fragment:
        raise HTTPException(503,"Identity provider not configured")
    headers={"Authorization":"Bearer "+credentials.credentials}
    if api_key: headers["apikey"]=api_key
    try:
        async with httpx.AsyncClient(timeout=5,follow_redirects=False) as client:
            response=await client.get(endpoint,headers=headers)
        if response.status_code in (400,401,403):
            raise HTTPException(401,"Invalid or expired access token",headers={"WWW-Authenticate":"Bearer"})
        response.raise_for_status()
        data=response.json()
        if not isinstance(data,dict): raise ValueError("Invalid identity")
        user_id=UUID(str(data.get("sub") or data.get("id")))
        return user_id
    except (httpx.HTTPError,ValueError,TypeError):
        raise HTTPException(503,"Identity provider unavailable")
