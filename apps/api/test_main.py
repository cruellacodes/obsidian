from main import classify

def test_taproot():
    assert classify("5120"+"ab"*32,0)[1]=="Public output key exposed"

def test_unused_is_not_safe():
    assert "unknown" in classify("0014"+"ab"*20,0)[1]

def test_reused():
    assert "likely revealed" in classify("76a914"+"ab"*20+"88ac",1)[1]

def test_script_hash():
    assert "Requires" in classify("a914"+"ab"*20+"87",1)[1]

def test_unknown():
    assert classify("",0)==("Unknown","Insufficient evidence")
