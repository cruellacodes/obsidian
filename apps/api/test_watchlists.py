import os
from uuid import uuid4
import pytest
from fastapi.testclient import TestClient
from main import app
import storage
import watchlists

ADDRESS="1BoatSLRHtKNngkdXEeobR76b53LETtpyT"

def test_anonymous_access_denied():
    with TestClient(app) as client:
        assert client.get("/v1/me/watchlist").status_code==401
        assert client.post("/v1/me/watchlist",json={"address":ADDRESS}).status_code==401
        assert client.delete("/v1/me/watchlist/"+ADDRESS).status_code==401

def test_missing_provider_fails_closed(monkeypatch):
    monkeypatch.delenv("AUTH_USERINFO_URL",raising=False)
    with TestClient(app) as client:
        assert client.get("/v1/me/watchlist",headers={"Authorization":"Bearer test"}).status_code==503

@pytest.mark.skipif(not os.getenv("OBSIDIAN_TEST_DATABASE_URL"),reason="Requires isolated integration database")
def test_owner_isolation(monkeypatch):
    monkeypatch.setenv("DATABASE_URL",os.environ["OBSIDIAN_TEST_DATABASE_URL"])
    storage.initialize()
    a,b=uuid4(),uuid4()
    watchlists.save_wallet(a,ADDRESS,"private A")
    assert watchlists.list_wallets(b)==[]
    assert not watchlists.delete_wallet(b,ADDRESS)
    watchlists.save_wallet(b,ADDRESS,"private B")
    assert watchlists.list_wallets(a)[0]["label"]=="private A"
    assert watchlists.list_wallets(b)[0]["label"]=="private B"
    monkeypatch.setattr(watchlists,"MAX_WALLETS",1)
    with pytest.raises(watchlists.QuotaExceeded):
        watchlists.save_wallet(a,"1A1zP1eP5QGefi2DMPTfTL5SLmv7DivfNa","other")
    assert watchlists.save_wallet(a,ADDRESS,"renamed")["label"]=="renamed"
    assert watchlists.delete_wallet(a,ADDRESS)
    assert len(watchlists.list_wallets(b))==1
    watchlists.delete_wallet(b,ADDRESS)
