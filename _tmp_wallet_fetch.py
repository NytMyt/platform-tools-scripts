import requests

for chain in ["bitcoin", "ethereum"]:
    url = f"https://api.blockchair.com/{chain}/addresses?limit=10&s=balance(desc)"
    try:
        r = requests.get(url, timeout=20)
        r.raise_for_status()
        data = r.json().get("data", [])
        print(f"\n[{chain.upper()}]")
        for row in data[:5]:
            print(row.get("address"), row.get("balance"))
    except Exception as e:
        print(f"[{chain}] ERROR: {e}")

try:
    rpc = "https://api.mainnet-beta.solana.com"
    payload = {"jsonrpc": "2.0", "id": 1, "method": "getVoteAccounts"}
    r = requests.post(rpc, json=payload, timeout=25)
    r.raise_for_status()
    j = r.json()
    cur = j.get("result", {}).get("current", [])
    cur_sorted = sorted(cur, key=lambda x: x.get("activatedStake", 0), reverse=True)
    print("\n[SOL_TOP_VOTE_ACCOUNTS]")
    for row in cur_sorted[:8]:
        print(row.get("votePubkey"), row.get("activatedStake"))
except Exception as e:
    print(f"[sol] ERROR: {e}")
