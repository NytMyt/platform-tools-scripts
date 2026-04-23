import requests
endpoints = [
    "https://api.mainnet-beta.solana.com",
    "https://solana-api.projectserum.com",
    "https://rpc.ankr.com/solana",
    "https://solana.public-rpc.com",
]
payload = {"jsonrpc":"2.0","id":1,"method":"getBalance","params":["CcaHc2L43ZWjwCHART3oZoJvHLAe9hzT2DJNUpBzoTN1"]}
for ep in endpoints:
    try:
        r = requests.post(ep, json=payload, timeout=20)
        print(ep, r.status_code)
        print(r.text[:120])
    except Exception as e:
        print(ep, "ERR", e)
