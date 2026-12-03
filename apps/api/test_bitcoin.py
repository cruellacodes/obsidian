import pytest
from bitcoin import decode_address
from intelligence import parse_feed

def test_mainnet_legacy():
    address="1BoatSLRHtKNngkdXEeobR76b53LETtpyT"
    assert decode_address(address)[1].startswith("76a914")

def test_genesis():
    assert decode_address("1A1zP1eP5QGefi2DMPTfTL5SLmv7DivfNa")[1]=="76a91462e907b15cbf27d5425399ebf6f0fb50ebb88f1888ac"

@pytest.mark.parametrize("address",["1BoatSLRHtKNngkdXEeobR76b53LETtpyX","bc1qinvalidaddress","seed phrase here","tb1qinvalidaddress"])
def test_invalid(address):
    with pytest.raises(ValueError): decode_address(address)

def test_feed():
    xml='<feed xmlns="http://www.w3.org/2005/Atom"><entry><id>https://arxiv.org/abs/1234.5678v1</id><title> Example  paper </title><summary>Test</summary></entry></feed>'
    assert parse_feed(xml)[0]["title"]=="Example paper"
    assert parse_feed(xml)[0]["practical_attack_confirmed"] is None
