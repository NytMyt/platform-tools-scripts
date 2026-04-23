import requests

eth_candidates = [
    "0x742d35Cc6634C0532925a3b844Bc454e4438f44e",
    "0x28C6c06298d514Db089934071355E5743bf21d60",
    "0x21a31Ee1afC51d94C2eFcCAa2092aD1028285549",
    "0xF977814e90dA44bFA03b6295A0616a897441aceC",
]
print("[ETH via Blockchair]")
for a in eth_candidates:
    url = f"https://api.blockchair.com/ethereum/dashboards/address/{a}?limit=0"
    try:
        r = requests.get(url, timeout=20)
        r.raise_for_status()
        data = r.json().get("data", {})
        node = data.get(a.lower()) or next(iter(data.values()))
        bal_wei = int(node.get("address", {}).get("balance", 0))
        print(a, bal_wei/1e18)
    except Exception as e:
        print(a, "ERROR", e)

btc_candidates = [
    "1A1zP1eP5QGefi2DMPTfTL5SLmv7DivfNa",
    "34xp4vRoCGJym3xR7yCVPFHoCNxv4Twseo",
    "1P5ZEDWTKTFGxQjZphgWPQUpe554WKDfHQ",
]
print("\n[BTC via Blockstream]")
for a in btc_candidates:
    try:
        u = f"https://blockstream.info/api/address/{a}"
        r = requests.get(u, timeout=20)
        r.raise_for_status()
        j = r.json()
        cs = j.get("chain_stats", {})
        bal = (cs.get("funded_txo_sum", 0) - cs.get("spent_txo_sum", 0))/100_000_000
        print(a, bal)
    except Exception as e:
        print(a, "ERROR", e)
