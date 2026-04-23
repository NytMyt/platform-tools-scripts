import requests, json

# ETH activity via Ethplorer
eth_addr = "0x742d35Cc6634C0532925a3b844Bc454e4438f44e"
urls = [
    f"https://api.ethplorer.io/getAddressHistory/{eth_addr}?apiKey=freekey&limit=2",
    f"https://api.ethplorer.io/getAddressTransactions/{eth_addr}?apiKey=freekey&limit=2",
]
for url in urls:
    try:
        r = requests.get(url, timeout=20)
        print("URL", url)
        print("STATUS", r.status_code)
        print(r.text[:600])
    except Exception as e:
        print(url, e)

# SOL parsed tx sample
rpc = "https://api.mainnet-beta.solana.com"
sig_resp = requests.post(rpc, json={"jsonrpc":"2.0","id":1,"method":"getSignaturesForAddress","params":["CcaHc2L43ZWjwCHART3oZoJvHLAe9hzT2DJNUpBzoTN1", {"limit":1}]}, timeout=20)
print("SOL SIG", sig_resp.status_code, sig_resp.text[:300])
try:
    sig = sig_resp.json()["result"][0]["signature"]
    tx_resp = requests.post(rpc, json={"jsonrpc":"2.0","id":1,"method":"getTransaction","params":[sig, {"encoding":"jsonParsed","maxSupportedTransactionVersion":0}]}, timeout=20)
    print("SOL TX", tx_resp.status_code)
    print(tx_resp.text[:800])
except Exception as e:
    print("SOL ERR", e)
