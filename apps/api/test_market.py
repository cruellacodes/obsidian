from datetime import datetime,timezone,timedelta
from market import normalize_candles,window_return
import pytest

def test_closed_candles():
    now=datetime(2026,1,1,12,30,tzinfo=timezone.utc)
    t=int(now.replace(minute=0).timestamp())
    rows=normalize_candles("BTC-USD",[[t,1,3,2,2,4],[t-3600,1,3,2,2,4]],now)
    assert len(rows)==1
    assert rows[0][1].hour==11

def test_bad_prices():
    with pytest.raises(ValueError): normalize_candles("BTC-USD",[[0,1,3,2,float("nan"),4]])

def test_returns_and_gaps():
    event=datetime(2026,1,1,12,30,tzinfo=timezone.utc)
    base=event.replace(minute=0)-timedelta(hours=1)
    rows=[{"started_at":base+timedelta(hours=i),"closing":100+i*10} for i in range(3)]
    assert window_return(rows,event,2)==pytest.approx(20)
    assert window_return([rows[0],rows[2]],event,2) is None
