#!/usr/bin/env python3
from web3 import Web3
import json

print("Testing Web3 connection...")

rpc_urls = [
    "https://polygon-rpc.com",
    "https://matic-mainnet.chainstacklabs.com",
    "https://polygon.llamarpc.com",
]

for url in rpc_urls:
    try:
        print(f"\nTesting: {url}")
        w3 = Web3(Web3.HTTPProvider(url))
        is_connected = w3.is_connected()
        print(f"Connected: {is_connected}")
        
        if is_connected:
            block = w3.eth.block_number
            print(f"Latest block: {block}")
    except Exception as e:
        print(f"Error: {str(e)}")
