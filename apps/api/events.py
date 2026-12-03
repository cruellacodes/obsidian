"""Conservative topic extraction. Mentions are not verified impacts."""
import re

RULES = {
    "RSA": r"\brsa(?:[- ]?\d+)?\b",
    "Elliptic curve": r"\b(?:elliptic[- ]curve|ecdlp|ecc|ecdsa|schnorr|ed25519|ed dsa|eddsa)\b",
    "SHA-256": r"\bsha[- ]?256\b",
    "Post-quantum signatures": r"\b(?:ml[- ]dsa|slh[- ]dsa|dilithium|sphincs\+|xmss)\b",
    "Post-quantum key establishment": r"\b(?:ml[- ]kem|kyber)\b",
    "Shor": r"\bshor(?:'s)?\b",
    "Grover": r"\bgrover(?:'s)?\b",
}
ASSETS = {"BTC": r"\b(?:bitcoin|btc)\b", "ETH": r"\b(?:ethereum|eth)\b", "SOL": r"\bsolana\b"}
RELATED = {"Elliptic curve": ["BTC","ETH","SOL"], "SHA-256": ["BTC"]}
def assess(item):
    text = " ".join(str(item.get(k,"")) for k in ("title","abstract"))
    evidence = []
    topics = []
    for label,pattern in RULES.items():
        match = re.search(pattern,text,re.I)
        if match:
            topics.append(label)
            evidence.append({"topic":label,"matched_text":match.group(),"source_url":item.get("url")})
    mentioned=[asset for asset,pattern in ASSETS.items() if re.search(pattern,text,re.I)]
    related=sorted({asset for topic in topics for asset in RELATED.get(topic,[])})
    source=item.get("source")
    kind={"arXiv":"research_discovery","Bitcoin BIPs":"protocol_repository_activity"}.get(source,"unclassified")
    return {"event_type":kind,"topics":topics,"mentioned_assets":mentioned,"potentially_related_assets":related,
            "evidence":evidence,"verification":"unreviewed","practical_attack_confirmed":None,
            "severity":None,"methodology_version":"0.1",
            "limitation":"Keyword evidence only. Related assets are contextual links, not established vulnerabilities or attack confirmation."}
