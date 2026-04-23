import requests

# BTC top wallets from blockchain.info
try:
    r = requests.get("https://blockchain.info/top-wallets?offset=0&limit=20", timeout=20)
    r.raise_for_status()
    j = r.json()
    print("[BTC_TOP_WALLETS]")
    for row in j.get("addresses", [])[:8]:
        print(row.get("address"), row.get("final_balance"))
except Exception as e:
    print("[BTC] ERROR", e)

# Validate ETH candidates balance via cloudflare RPC
eth_candidates = [
    "0x742d35Cc6634C0532925a3b844Bc454e4438f44e",
    "0x28C6c06298d514Db089934071355E5743bf21d60",
    "0x21a31Ee1afC51d94C2eFcCAa2092aD1028285549",
    "0xF977814e90dA44bFA03b6295A0616a897441aceC",
]

rpc = "https://cloudflare-eth.com"
print("\n[ETH_CANDIDATES_BALANCE]")
for addr in eth_candidates:
    payload = {
        "jsonrpc": "2.0",
        "id": 1,
        "method": "eth_getBalance",
        "params": [addr, "latest"]
    }
    try:
        r = requests.post(rpc, json=payload, timeout=20)
        r.raise_for_status()
        balance_hex = r.json().get("result", "0x0")
        bal_eth = int(balance_hex, 16) / 1e18
        print(addr, bal_eth)
    except Exception as e:
        print(addr, "ERROR", e)
