import requests
rpc = "https://eth.llamarpc.com"
eth_candidates = [
    "0x742d35Cc6634C0532925a3b844Bc454e4438f44e",
    "0x28C6c06298d514Db089934071355E5743bf21d60",
    "0x21a31Ee1afC51d94C2eFcCAa2092aD1028285549",
    "0xF977814e90dA44bFA03b6295A0616a897441aceC",
]
for a in eth_candidates:
    payload = {"jsonrpc":"2.0","id":1,"method":"eth_getBalance","params":[a,"latest"]}
    try:
        r = requests.post(rpc, json=payload, timeout=20)
        r.raise_for_status()
        j = r.json()
        bal = int(j.get("result", "0x0"), 16) / 1e18
        print(a, bal)
    except Exception as e:
        print(a, "ERROR", e)
