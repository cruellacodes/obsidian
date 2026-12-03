from fastapi.testclient import TestClient
from main import app

def test_health_headers():
    with TestClient(app) as client:
        result=client.get("/health")
        assert result.status_code==200
        assert result.headers["cache-control"]=="no-store"

def test_large_body():
    with TestClient(app) as client:
        assert client.post("/v1/scan",content="x"*5000).status_code==413

def test_invalid_market():
    with TestClient(app) as client:
        assert client.get("/v1/markets/INVALID").status_code==404

def test_invalid_address():
    with TestClient(app) as client:
        assert client.post("/v1/scan",json={"address":"bc1qinvalidaddress"}).status_code==422
