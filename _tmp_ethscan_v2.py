import requests

eth_candidates = [
    "0x742d35Cc6634C0532925a3b844Bc454e4438f44e",
    "0x28C6c06298d514Db089934071355E5743bf21d60",
    "0x21a31Ee1afC51d94C2eFcCAa2092aD1028285549",
    "0xF977814e90dA44bFA03b6295A0616a897441aceC",
]
for a in eth_candidates:
    url = f"https://api.etherscan.io/v2/api?chainid=1&module=account&action=balance&address={a}&tag=latest&apikey=YourApiKeyToken"
    try:
        r = requests.get(url, timeout=20)
        r.raise_for_status()
        j = r.json()
        result = j.get("result", "0")
        bal = int(result) / 1e18 if str(result).isdigit() else result
        print(a, j.get("status"), j.get("message"), bal)
    except Exception as e:
        print(a, "ERROR", e)
