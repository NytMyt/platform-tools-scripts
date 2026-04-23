import requests
rpc = "https://api.mainnet-beta.solana.com"
sols = [
"CcaHc2L43ZWjwCHART3oZoJvHLAe9hzT2DJNUpBzoTN1",
"he1iusunGwqrNtafDtLdhsUQDFvo13z9sUa36PauBtk",
"3N7s9zXMZ4QqvHQR15t5GNHyqc89KduzMP7423eWiD5g",
]
for a in sols:
    payload = {"jsonrpc":"2.0","id":1,"method":"getBalance","params":[a]}
    r = requests.post(rpc, json=payload, timeout=25)
    j = r.json()
    if j.get("error"):
        print(a, "ERR", j["error"])
    else:
        sol = j.get("result", {}).get("value", 0)/1_000_000_000
        print(a, sol)
