#!/usr/bin/env python3
"""
BEER Token - Claim Mining Rewards
Withdraw your earned BEER tokens from the mining pool
"""

import json
import sys
from web3 import Web3
from eth_account import Account

# ====== CONFIGURATION ======
MINING_POOL_ADDRESS = "0xae76a5E921A710C9523445Caeed5060D4d9b2ddE"  # Mining Pool Contract
BEER_TOKEN_ADDRESS = "0xFB36aC3c58d10a2393CEef471C5a15E438e0787d"
RPC_URL = "https://polygon-rpc.com"

# Mining Pool Contract ABI
MINING_POOL_ABI = json.loads('''[
    {
        "inputs": [],
        "name": "claimRewards",
        "outputs": [{"internalType": "uint256", "name": "", "type": "uint256"}],
        "stateMutability": "nonpayable",
        "type": "function"
    },
    {
        "inputs": [{"internalType": "address", "name": "miner", "type": "address"}],
        "name": "getPendingRewards",
        "outputs": [{"internalType": "uint256", "name": "", "type": "uint256"}],
        "stateMutability": "view",
        "type": "function"
    },
    {
        "inputs": [],
        "name": "getPoolStats",
        "outputs": [{"internalType": "uint256[]", "name": "", "type": "uint256[]"}],
        "stateMutability": "view",
        "type": "function"
    }
]''')

def get_pending_rewards(wallet_address: str) -> float:
    """Get pending mining rewards for wallet"""
    if not MINING_POOL_ADDRESS:
        print("❌ Mining pool not configured!")
        return 0
    
    try:
        w3 = Web3(Web3.HTTPProvider(RPC_URL))
        pool_contract = w3.eth.contract(
            address=Web3.to_checksum_address(MINING_POOL_ADDRESS),
            abi=MINING_POOL_ABI
        )
        
        rewards = pool_contract.functions.getPendingRewards(
            Web3.to_checksum_address(wallet_address)
        ).call()
        
        return rewards / 10**18
    except Exception as e:
        print(f"❌ Error fetching rewards: {e}")
        return 0

def claim_rewards(wallet_address: str, private_key: str) -> bool:
    """
    Claim mining rewards
    
    Args:
        wallet_address: Your wallet address
        private_key: Your private key
    
    Returns:
        True if successful
    """
    if not MINING_POOL_ADDRESS:
        print("❌ Mining pool address not configured!")
        return False
    
    try:
        # Connect to blockchain
        w3 = Web3(Web3.HTTPProvider(RPC_URL))
        
        if not w3.is_connected():
            print("❌ Cannot connect to blockchain!")
            return False
        
        # Create account
        account = Account.from_key(private_key)
        print(f"📍 Wallet: {account.address}")
        
        # Check balance
        balance = w3.eth.get_balance(account.address)
        balance_matic = w3.from_wei(balance, 'ether')
        print(f"💰 MATIC Balance: {balance_matic:.4f}")
        
        if balance_matic < 0.01:
            print("⚠️  Insufficient MATIC for gas fees!")
            return False
        
        # Get contract
        pool_contract = w3.eth.contract(
            address=Web3.to_checksum_address(MINING_POOL_ADDRESS),
            abi=MINING_POOL_ABI
        )
        
        # Check pending rewards
        pending = pool_contract.functions.getPendingRewards(
            Web3.to_checksum_address(wallet_address)
        ).call()
        
        pending_beer = pending / 10**18
        print(f"\n💎 Pending Rewards: {pending_beer:.2f} BEER")
        
        if pending == 0:
            print("ℹ️  No pending rewards to claim!")
            return False
        
        # Build transaction
        print("\n📤 Claiming rewards...")
        nonce = w3.eth.get_transaction_count(account.address)
        
        tx = pool_contract.functions.claimRewards().build_transaction({
            'from': account.address,
            'nonce': nonce,
            'gas': 200000,
            'gasPrice': w3.eth.gas_price,
        })
        
        # Sign transaction
        signed_tx = w3.eth.account.sign_transaction(tx, private_key)
        
        # Send transaction
        tx_hash = w3.eth.send_raw_transaction(signed_tx.rawTransaction)
        print(f"✅ Transaction sent: {tx_hash.hex()}")
        
        # Wait for receipt
        print("⏳ Waiting for confirmation...")
        receipt = w3.eth.wait_for_transaction_receipt(tx_hash, timeout=120)
        
        if receipt['status'] == 1:
            print(f"""
    ✅ REWARDS CLAIMED!
    
    💎 Amount: {pending_beer:.2f} BEER
    📤 TX Hash: {tx_hash.hex()}
    🔗 View: https://polygonscan.com/tx/{tx_hash.hex()}
    
    Your BEER tokens are now in your wallet! 🎉
            """)
            return True
        else:
            print("❌ Transaction failed!")
            return False
    
    except Exception as e:
        print(f"❌ Error: {e}")
        import traceback
        traceback.print_exc()
        return False

def show_pool_stats():
    """Show mining pool statistics"""
    if not MINING_POOL_ADDRESS:
        print("❌ Mining pool not configured!")
        return
    
    try:
        w3 = Web3(Web3.HTTPProvider(RPC_URL))
        pool_contract = w3.eth.contract(
            address=Web3.to_checksum_address(MINING_POOL_ADDRESS),
            abi=MINING_POOL_ABI
        )
        
        stats = pool_contract.functions.getPoolStats().call()
        
        print(f"""
    📊 BEER MINING POOL STATISTICS
    ════════════════════════════════
    Current Block:     {stats[0]}
    Active Miners:     {stats[1]}
    Total Blocks Mined: {stats[2]}
    Total Rewards:     {stats[3] / 10**18:.2f} BEER
        """)
    except Exception as e:
        print(f"❌ Error fetching stats: {e}")

def main():
    """Main entry point"""
    import argparse
    
    parser = argparse.ArgumentParser(description="🍺 BEER Mining Rewards Claimer")
    parser.add_argument("action", choices=["claim", "balance", "stats"], 
                       help="Action to perform")
    parser.add_argument("--wallet", help="Your wallet address")
    parser.add_argument("--key", help="Your private key (⚠️  KEEP SAFE!)")
    parser.add_argument("--pool", help="Mining pool contract address")
    
    args = parser.parse_args()
    
    # Set pool address if provided
    global MINING_POOL_ADDRESS
    if args.pool:
        MINING_POOL_ADDRESS = args.pool
    
    if args.action == "claim":
        if not args.wallet or not args.key:
            print("❌ Required: --wallet and --key")
            return
        claim_rewards(args.wallet, args.key)
    
    elif args.action == "balance":
        if not args.wallet:
            print("❌ Required: --wallet")
            return
        balance = get_pending_rewards(args.wallet)
        print(f"💎 Pending Rewards: {balance:.2f} BEER")
    
    elif args.action == "stats":
        show_pool_stats()

if __name__ == "__main__":
    main()
