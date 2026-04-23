import requests
rpc = "https://api.mainnet-beta.solana.com"
payload = {"jsonrpc":"2.0","id":1,"method":"getLargestAccounts"}
r = requests.post(rpc, json=payload, timeout=25)
r.raise_for_status()
j = r.json()
vals = j.get("result", {}).get("value", [])
print("[SOL_LARGEST_ACCOUNTS]")
for row in vals[:8]:
    print(row.get("address"), float(row.get("lamports", 0))/1_000_000_000)
