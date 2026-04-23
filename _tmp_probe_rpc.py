import requests

eth_eps = [
    "https://eth.llamarpc.com",
    "https://ethereum.publicnode.com",
    "https://rpc.ankr.com/eth",
    "https://cloudflare-eth.com",
]
sol_eps = [
    "https://api.mainnet-beta.solana.com",
    "https://solana.drpc.org",
    "https://api.testnet.solana.com"
]

print('[ETH_ENDPOINTS]')
for ep in eth_eps:
    payload = {"jsonrpc":"2.0","id":1,"method":"eth_blockNumber","params":[]}
    try:
        r = requests.post(ep, json=payload, timeout=10)
        ok = r.status_code
        text = r.text[:80].replace('\n',' ')
        print(ep, ok, text)
    except Exception as e:
        print(ep, 'ERR', e)

print('\n[SOL_ENDPOINTS]')
for ep in sol_eps:
    payload = {"jsonrpc":"2.0","id":1,"method":"getHealth"}
    try:
        r = requests.post(ep, json=payload, timeout=10)
        ok = r.status_code
        text = r.text[:80].replace('\n',' ')
        print(ep, ok, text)
    except Exception as e:
        print(ep, 'ERR', e)
