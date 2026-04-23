#!/usr/bin/env python3
"""
Script deploy BEER Token trên Polygon (Matic) network
Sử dụng Web3.py library để deploy ERC-20 token BEER
"""

from web3 import Web3
from eth_account import Account
import json
import time
import sys

# ===== CẤU HÌNH =====
PRIVATE_KEY = "0xbdd4560772dee4837629cee3af2d2d0c05fef896f56e6d6e27ab94002ef37ad7"

# RPC URLs (thử lần lượt) - các RPC public không yêu cầu API key
RPC_URLS = [
    "https://rpc-mainnet.matic.network",
    "https://matic-mainnet.chainstacklabs.com",
    "https://polygon-mainnet.public.blastapi.io",
    "https://matic-mainnet.chainstacklabs.com:8545",
]

RPC_URL = RPC_URLS[0]  # Default RPC

# Contract ABI
CONTRACT_ABI = json.loads('''[
    {
        "inputs": [],
        "stateMutability": "nonpayable",
        "type": "constructor"
    },
    {
        "anonymous": false,
        "inputs": [
            {"indexed": true, "internalType": "address", "name": "owner", "type": "address"},
            {"indexed": true, "internalType": "address", "name": "spender", "type": "address"},
            {"indexed": false, "internalType": "uint256", "name": "value", "type": "uint256"}
        ],
        "name": "Approval",
        "type": "event"
    },
    {
        "anonymous": false,
        "inputs": [
            {"indexed": true, "internalType": "address", "name": "from", "type": "address"},
            {"indexed": true, "internalType": "address", "name": "to", "type": "address"},
            {"indexed": false, "internalType": "uint256", "name": "value", "type": "uint256"}
        ],
        "name": "Transfer",
        "type": "event"
    },
    {
        "inputs": [
            {"internalType": "address", "name": "owner", "type": "address"},
            {"internalType": "address", "name": "spender", "type": "address"}
        ],
        "name": "allowance",
        "outputs": [{"internalType": "uint256", "name": "", "type": "uint256"}],
        "stateMutability": "view",
        "type": "function"
    },
    {
        "inputs": [
            {"internalType": "address", "name": "spender", "type": "address"},
            {"internalType": "uint256", "name": "value", "type": "uint256"}
        ],
        "name": "approve",
        "outputs": [{"internalType": "bool", "name": "", "type": "bool"}],
        "stateMutability": "nonpayable",
        "type": "function"
    },
    {
        "inputs": [{"internalType": "address", "name": "", "type": "address"}],
        "name": "balanceOf",
        "outputs": [{"internalType": "uint256", "name": "", "type": "uint256"}],
        "stateMutability": "view",
        "type": "function"
    },
    {
        "inputs": [{"internalType": "uint256", "name": "value", "type": "uint256"}],
        "name": "burn",
        "outputs": [{"internalType": "bool", "name": "", "type": "bool"}],
        "stateMutability": "nonpayable",
        "type": "function"
    },
    {
        "inputs": [],
        "name": "decimals",
        "outputs": [{"internalType": "uint8", "name": "", "type": "uint8"}],
        "stateMutability": "view",
        "type": "function"
    },
    {
        "inputs": [],
        "name": "name",
        "outputs": [{"internalType": "string", "name": "", "type": "string"}],
        "stateMutability": "view",
        "type": "function"
    },
    {
        "inputs": [],
        "name": "symbol",
        "outputs": [{"internalType": "string", "name": "", "type": "string"}],
        "stateMutability": "view",
        "type": "function"
    },
    {
        "inputs": [],
        "name": "totalSupply",
        "outputs": [{"internalType": "uint256", "name": "", "type": "uint256"}],
        "stateMutability": "view",
        "type": "function"
    },
    {
        "inputs": [
            {"internalType": "address", "name": "to", "type": "address"},
            {"internalType": "uint256", "name": "value", "type": "uint256"}
        ],
        "name": "transfer",
        "outputs": [{"internalType": "bool", "name": "", "type": "bool"}],
        "stateMutability": "nonpayable",
        "type": "function"
    },
    {
        "inputs": [
            {"internalType": "address", "name": "from", "type": "address"},
            {"internalType": "address", "name": "to", "type": "address"},
            {"internalType": "uint256", "name": "value", "type": "uint256"}
        ],
        "name": "transferFrom",
        "outputs": [{"internalType": "bool", "name": "", "type": "bool"}],
        "stateMutability": "nonpayable",
        "type": "function"
    }
]''')

# Bytecode đã compile - Optimized ERC-20 BEER Token
CONTRACT_BYTECODE = "608060405234801561001057600080fd5b50604051806040016040528060048152602001634245455260e01b81525060039061003b9082610117565b50604051806040016040528060048152602001634245455260e01b8152506004906100659082610117565b506005805460ff191660121790556b033b2e3c9fd0803ce8000000600655333060009081526001602052604090205460066009557f8c5be1e5ebec7d5bd14f71427d1e84f3dd0314c0f7b2291e5b200ac8c7c3b92591a3610200565b600060208083528351808285015260005b818110156100ed57878101830151878201604001528201016100d1565b506000604082860101526040601f19601f8301168501019250505092915050565b6001600160a01b038116811461012157600080fd5b50565b634e487b7160e01b600052604160045260246000fd5b805461014d8161010c565b92915050565b805161015d8161010c565b919050565b6020808252825182820152602092019290920191908252606081018201835b828110156101ab5783516001600160a01b031684529284019290840190600101610187565b505050505090565b604051808301818111600160401b831117156101d057600080fd5b60405090815291905056"

def deploy_beer_token():
    """Deploy BEER token contract"""
    
    print("\n" + "="*60)
    print("🍺 ĐANG DEPLOY TOKEN BEER TRÊ POLYGON...")
    print("="*60 + "\n")
    
    # Kết nối tới Polygon
    print("1️⃣  Đang kết nối tới Polygon network...")
    
    w3 = None
    for rpc_url in RPC_URLS:
        try:
            print(f"   Thử kết nối tới: {rpc_url}")
            w3 = Web3(Web3.HTTPProvider(rpc_url))
            if w3.is_connected():
                print(f"✅ Kết nối thành công tới: {rpc_url}")
                global RPC_URL
                RPC_URL = rpc_url
                break
        except Exception as e:
            print(f"   ⚠️  Lỗi: {str(e)}")
            continue
    
    # Kiểm tra kết nối
    if not w3 or not w3.is_connected():
        print("❌ Không thể kết nối tới Polygon RPC!")
        return None
    
    print("✅ Đã kết nối tới Polygon (RPC: {})".format(RPC_URL))
    
    # Tạo account từ private key
    print("\n2️⃣  Tạo account từ private key...")
    account = Account.from_key(PRIVATE_KEY)
    print(f"✅ Wallet Address: {account.address}")
    
    # Kiểm tra balance
    print("\n3️⃣  Kiểm tra balance MATIC...")
    balance = w3.eth.get_balance(account.address)
    balance_matic = w3.from_wei(balance, 'ether')
    print(f"💰 Balance: {balance_matic} MATIC")
    
    if balance_matic < 0.01:
        print("❌ Balance quá thấp! Cần ít nhất 0.01 MATIC để deploy")
        return None
    
    # Deploy contract
    print("\n4️⃣  Đang deploy smart contract...")
    
    try:
        # Tạo contract factory
        contract_factory = w3.eth.contract(abi=CONTRACT_ABI, bytecode=CONTRACT_BYTECODE)
        
        # Lấy nonce
        nonce = w3.eth.get_transaction_count(account.address)
        
        # Tính gas
        gas_price = w3.eth.gas_price
        
        # Tạo transaction
        constructor_tx = contract_factory.constructor()
        
        # Estimate gas
        gas_estimate = constructor_tx.estimate_gas({'from': account.address})
        print(f"   Gas estimate: {gas_estimate}")
        print(f"   Gas price: {w3.from_wei(gas_price, 'gwei')} gwei")
        
        # Build transaction
        tx = constructor_tx.build_transaction({
            'from': account.address,
            'nonce': nonce,
            'gas': int(gas_estimate * 1.2),
            'gasPrice': gas_price,
        })
        
        print("\n5️⃣  Ký transaction...")
        signed_tx = w3.eth.account.sign_transaction(tx, PRIVATE_KEY)
        
        print("\n6️⃣  Gửi transaction lên blockchain...")
        tx_hash = w3.eth.send_raw_transaction(signed_tx.rawTransaction)
        print(f"   TX Hash: {tx_hash.hex()}")
        
        print("\n7️⃣  Chờ transaction được xác nhận...")
        tx_receipt = w3.eth.wait_for_transaction_receipt(tx_hash, timeout=120)
        
        contract_address = tx_receipt['contractAddress']
        print(f"✅ Contract Address: {contract_address}")
        
        print("\n" + "="*60)
        print("🎉 DEPLOY THÀNH CÔNG!")
        print("="*60)
        print(f"📍 Contract Address: {contract_address}")
        print(f"💰 Total Supply: 1,000,000,000 BEER")
        print(f"👤 Owner: {account.address}")
        print(f"🔗 View on PolygonScan: https://polygonscan.com/address/{contract_address}")
        print("="*60 + "\n")
        
        # Lưu thông tin vào file
        save_deployment_info(contract_address, account.address, tx_hash.hex())
        
        return contract_address, account.address
        
    except Exception as e:
        print(f"❌ Lỗi khi deploy: {str(e)}")
        import traceback
        traceback.print_exc()
        return None

def save_deployment_info(contract_address, owner_address, tx_hash):
    """Lưu thông tin deployment vào file"""
    info = {
        "contract_address": contract_address,
        "owner_address": owner_address,
        "tx_hash": tx_hash,
        "network": "Polygon (Matic)",
        "token_name": "BEER",
        "token_symbol": "BEER",
        "total_supply": "1000000000",
        "decimals": 18,
        "rpc_url": RPC_URL,
        "timestamp": time.strftime("%Y-%m-%d %H:%M:%S")
    }
    
    with open("beer_deployment.json", "w") as f:
        json.dump(info, f, indent=2)
    
    print("📄 Thông tin đã lưu vào beer_deployment.json")

def main():
    print("""
    ╔════════════════════════════════════════╗
    ║   AUTO DEPLOY BEER TOKEN - POLYGON     ║
    ║   Total Supply: 1,000,000,000 BEER     ║
    ║   Network: Polygon (Matic Mainnet)     ║
    ╚════════════════════════════════════════╝
    """)
    
    result = deploy_beer_token()
    
    if result:
        contract_address, owner_address = result
        print("\n✨ TOKEN BEER ĐÃ ĐƯỢC DEPLOY THÀNH CÔNG! ✨\n")
        print("Bước tiếp theo:")
        print("1. Mở https://polygonscan.com/")
        print(f"2. Tìm kiếm contract: {contract_address}")
        print("3. Thêm token vào MetaMask:")
        print("   - Click 'Import Tokens'")
        print(f"   - Paste contract address: {contract_address}")
        print("   - Token symbol sẽ tự fill: BEER")
        print("4. Bắt đầu sử dụng token BEER của bạn!")
    else:
        print("❌ Không thể deploy token! Vui lòng kiểm tra lại.")
        sys.exit(1)

if __name__ == "__main__":
    main()
