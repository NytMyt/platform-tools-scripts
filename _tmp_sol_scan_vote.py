import requests, time
rpc = "https://api.mainnet-beta.solana.com"

# lấy danh sách vote accounts (ít khi bị chặn hơn)
r = requests.post(rpc, json={"jsonrpc":"2.0","id":1,"method":"getVoteAccounts"}, timeout=25)
r.raise_for_status()
cur = r.json().get("result", {}).get("current", [])
cur_sorted = sorted(cur, key=lambda x: x.get("activatedStake", 0), reverse=True)

found = []
for i, row in enumerate(cur_sorted[:120], 1):
    addr = row.get("votePubkey")
    payload = {"jsonrpc":"2.0","id":1,"method":"getBalance","params":[addr]}
    try:
        rb = requests.post(rpc, json=payload, timeout=25)
        if rb.status_code == 429:
            time.sleep(1.2)
            continue
        rb.raise_for_status()
        jb = rb.json()
        if jb.get("error"):
            continue
        sol = jb.get("result", {}).get("value", 0) / 1_000_000_000
        if sol >= 1000:
            found.append((addr, sol))
            print("FOUND", addr, sol)
        if len(found) >= 4:
            break
        time.sleep(0.25)
    except Exception:
        time.sleep(0.8)
        continue

print("\nTOTAL_FOUND", len(found))
for a, s in found:
    print(a, s)
