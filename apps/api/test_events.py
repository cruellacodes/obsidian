from events import assess
from sources import normalize_commits
import pytest

def test_claim_not_confirmation():
    result=assess({"title":"Bitcoin RSA broken? ECDSA quantum attack","source":"arXiv","url":"https://example.org"})
    assert result["practical_attack_confirmed"] is None
    assert result["severity"] is None
    assert result["mentioned_assets"]==["BTC"]
    assert "RSA" in result["topics"]
    assert result["verification"]=="unreviewed"

def test_no_false_asset_mapping():
    result=assess({"title":"RSA factoring research","source":"arXiv"})
    assert result["potentially_related_assets"]==[]

def test_commit_normalization():
    sha="a"*40
    date="2026-01-01T00:00:00Z"
    result=normalize_commits([{"sha":sha,"commit":{"message":"Update proposal","committer":{"date":date}}}],"bip-0360.mediawiki")[0]
    assert result["id"]==sha
    assert assess(result)["event_type"]=="protocol_repository_activity"
    assert result["practical_attack_confirmed"] is None

def test_malformed_commit():
    with pytest.raises(ValueError): normalize_commits({}, "bip-0360.mediawiki")
