import requests
endpoints=["https://solana.public-rpc.com","https://solana-api.projectserum.com"]
p={"jsonrpc":"2.0","id":1,"method":"getBalance","params":["CcaHc2L43ZWjwCHART3oZoJvHLAe9hzT2DJNUpBzoTN1"]}
for ep in endpoints:
    try:
        r=requests.post(ep,json=p,timeout=12)
        print(ep,r.status_code,r.text[:120])
    except Exception as e:
        print(ep,'ERR',e)
