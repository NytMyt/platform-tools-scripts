import requests
for rpc in ["https://solana-rpc.publicnode.com", "https://rpc.ankr.com/solana", "https://api.mainnet-beta.solana.com"]:
    payload = {"jsonrpc":"2.0","id":1,"method":"getLargestAccounts"}
    try:
        r = requests.post(rpc, json=payload, timeout=25)
        r.raise_for_status()
        j = r.json()
        vals = j.get("result", {}).get("value", [])
        print("RPC", rpc)
        for row in vals[:5]:
            print(row.get("address"), float(row.get("lamports", 0))/1_000_000_000)
        break
    except Exception as e:
        print("RPC", rpc, "ERROR", e)
