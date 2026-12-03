import os
import pytest
import storage

def test_canonical_versions():
    assert storage.canonical_id("arXiv","1234.56789v2")=="1234.56789"
    assert storage.canonical_id("other","1234v2")=="1234v2"

@pytest.mark.skipif(not os.getenv("OBSIDIAN_TEST_DATABASE_URL"),reason="Requires isolated integration database")
def test_persistence(monkeypatch):
    monkeypatch.setenv("DATABASE_URL",os.environ["OBSIDIAN_TEST_DATABASE_URL"])
    storage.initialize()
    item={"source":"arXiv","id":"9999.12345v1","title":"Test","published_at":"2020-01-01T00:00:00Z","updated_at":"2020-01-01T00:00:00Z"}
    storage.store_batch([item])
    newer={**item,"id":"9999.12345v2","title":"Updated","updated_at":"2020-01-02T00:00:00Z"}
    storage.store_batch([newer,item])
    with storage.connect() as db:
        row=db.execute("SELECT title FROM obsidian_private.research WHERE source='arXiv' AND external_id='9999.12345'").fetchone()
        assert row["title"]=="Updated"
    assert storage.read_feed()["storage"]=="postgresql"
