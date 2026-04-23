import requests
cands = [
"3LYJfcfHPXYJreMsASk2jkn69LWEYKzexb",
"3D2oetdNuZUqQHPJmcMDDHYoqkyNVsFk9r",
"3QJmV3qfvL9SuYo34YihAf3sRCW3qSinyC",
"bc1qxy2kgdygjrsqtzq2n0yrf2493p83kkfjhx0wlh",
"3fup...",
]
for a in cands:
    if "..." in a:
        continue
    try:
        r = requests.get(f"https://blockstream.info/api/address/{a}", timeout=20)
        r.raise_for_status()
        j = r.json()
        cs = j.get("chain_stats", {})
        bal = (cs.get("funded_txo_sum", 0)-cs.get("spent_txo_sum", 0))/1e8
        print(a, bal)
    except Exception as e:
        print(a, "ERR", e)
