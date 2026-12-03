"""Deterministic mainnet address decoding; no private key material accepted."""
import hashlib

BASE58 = "123456789ABCDEFGHJKLMNPQRSTUVWXYZabcdefghijkmnopqrstuvwxyz"
BECH32 = "qpzry9x8gf2tvdw0s3jn54khce6mua7l"

def decode_address(address: str) -> tuple[str,str]:
    if address.startswith(("1","3")) and 26 <= len(address) <= 35:
        n = 0
        for c in address:
            n = n*58 + BASE58.index(c)
        raw = b"\x00"*(len(address)-len(address.lstrip("1"))) + n.to_bytes((n.bit_length()+7)//8,"big")
        if len(raw)!=25 or hashlib.sha256(hashlib.sha256(raw[:-4]).digest()).digest()[:4]!=raw[-4:]:
            raise ValueError("Invalid address checksum")
        payload=raw[1:21].hex()
        if raw[0]==0: return address,"76a914"+payload+"88ac"
        if raw[0]==5: return address,"a914"+payload+"87"
        raise ValueError("Not a mainnet address")
    if len(address)>90 or (address.lower()!=address and address.upper()!=address):
        raise ValueError("Invalid Bech32 address")
    address=address.lower()
    if not address.startswith("bc1") or len(address)<14:
        raise ValueError("Not a mainnet address")
    data=[BECH32.index(c) for c in address[3:]]
    chk=1
    for v in [3,3,0,2,3]+data:
        top=chk>>25
        chk=((chk&0x1ffffff)<<5)^v
        for i,g in enumerate([0x3b6a57b2,0x26508e6d,0x1ea119fa,0x3d4233dd,0x2a1462b3]):
            if (top>>i)&1: chk^=g
    version=data[0]
    if version>16 or chk!=(1 if version==0 else 0x2bc830a3):
        raise ValueError("Invalid witness checksum/version")
    acc=bits=0
    program=bytearray()
    for v in data[1:-6]:
        acc=(acc<<5)|v
        bits+=5
        if bits>=8:
            bits-=8
            program.append((acc>>bits)&255)
    if bits>=5 or ((acc<<(8-bits))&255) or not 2<=len(program)<=40 or (version==0 and len(program) not in (20,32)):
        raise ValueError("Invalid witness program")
    return address,bytes([0 if version==0 else 0x50+version,len(program)]).hex()+program.hex()
