import requests
rpcs = [
    "https://solana-mainnet.g.alchemy.com/v2/demo",
    "https://api.mainnet-beta.solana.com",
]
payload = {"jsonrpc":"2.0","id":1,"method":"getLargestAccounts"}
for rpc in rpcs:
    try:
        r = requests.post(rpc, json=payload, timeout=25)
        r.raise_for_status()
        j = r.json()
        if j.get("error"):
            print("RPC", rpc, "ERR", j["error"])
            continue
        print("RPC", rpc)
        for row in j.get("result", {}).get("value", [])[:6]:
            print(row.get("address"), float(row.get("lamports",0))/1e9)
        break
    except Exception as e:
        print("RPC", rpc, "HTTPERR", e)
