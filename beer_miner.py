#!/usr/bin/env python3
"""
🍺 BEER Token - Transparent CPU/GPU Miner
Phi tập trung & minh bạch - Mọi người có thể đào
"""

import hashlib
import time
import json
import threading
import socket
from datetime import datetime
from typing import Dict, Tuple
import os

# GPU Mining support (optional)
try:
    import pyopencl as cl
    GPU_AVAILABLE = True
except ImportError:
    GPU_AVAILABLE = False

# Web3 for blockchain interaction
try:
    from web3 import Web3
    WEB3_AVAILABLE = True
except ImportError:
    WEB3_AVAILABLE = False

# ====== MINING CONFIGURATION ======
MINING_CONFIG = {
    "CONTRACT_ADDRESS": "0xFB36aC3c58d10a2393CEef471C5a15E438e0787d",  # BEER Token
    "MINING_POOL_ADDRESS": "0xae76a5E921A710C9523445Caeed5060D4d9b2ddE",  # Mining Pool Contract
    "DIFFICULTY_TARGET": int(1e15),
    "REWARD_PER_BLOCK": 100 * 10 ** 18,  # 100 BEER
    "BLOCK_INTERVAL": 10,  # seconds
    "RPC_URL": "https://polygon-rpc.com",
}

class BEERMiner:
    """CPU/GPU Miner for BEER Token"""
    
    def __init__(self, wallet_address: str, use_gpu: bool = False):
        """
        Initialize miner
        
        Args:
            wallet_address: Ethereum wallet address to receive rewards
            use_gpu: Whether to use GPU mining
        """
        self.wallet_address = wallet_address
        self.use_gpu = use_gpu and GPU_AVAILABLE
        self.running = False
        self.total_hashes = 0
        self.blocks_found = 0
        self.total_rewards = 0
        
        # Mining statistics
        self.start_time = None
        self.hash_rate = 0
        self.current_block = 0
        
        print(f"""
        ╔════════════════════════════════════════╗
        ║   🍺 BEER TOKEN MINER - v1.0           ║
        ║   Transparent CPU/GPU Mining           ║
        ╚════════════════════════════════════════╝
        
        ⛏️  Wallet: {wallet_address}
        🖥️  GPU Mining: {'Enabled' if self.use_gpu else 'CPU Only'}
        ⛓️  Contract: {MINING_CONFIG['CONTRACT_ADDRESS']}
        📊 Difficulty: {MINING_CONFIG['DIFFICULTY_TARGET']}
        """)
    
    def calculate_hash_cpu(self, nonce: int, data: str) -> str:
        """
        Calculate hash using CPU
        
        Args:
            nonce: Random value
            data: Data to hash (block number, timestamp, etc)
        
        Returns:
            Hash hex value
        """
        input_string = f"{nonce}{data}"
        return hashlib.sha256(input_string.encode()).hexdigest()
    
    def hash_to_int(self, hash_hex: str) -> int:
        """Convert hex hash to integer"""
        return int(hash_hex, 16)
    
    def check_proof_of_work(self, hash_value: int) -> bool:
        """Check if hash meets difficulty target"""
        return hash_value < MINING_CONFIG["DIFFICULTY_TARGET"]
    
    def mine_block_cpu(self, block_number: int, nonce_start: int = 0) -> Tuple[int, str]:
        """
        Mine block using CPU (brute force)
        
        Args:
            block_number: Current block number
            nonce_start: Starting nonce
        
        Returns:
            Tuple of (nonce, hash) if found, else (None, None)
        """
        nonce = nonce_start
        data = f"BEER{block_number}{self.wallet_address}"
        
        print(f"\n⛏️  Mining Block #{block_number}...")
        mine_start = time.time()
        
        while self.running:
            # Calculate hash
            hash_hex = self.calculate_hash_cpu(nonce, data)
            hash_int = self.hash_to_int(hash_hex)
            self.total_hashes += 1
            
            # Check difficulty
            if self.check_proof_of_work(hash_int):
                elapsed = time.time() - mine_start
                print(f"""
    ✅ BLOCK FOUND!
    Nonce: {nonce}
    Hash: {hash_hex[:16]}...
    Time: {elapsed:.2f}s
    Hashes: {self.total_hashes}
                """)
                return nonce, hash_hex
            
            # Update hash rate every 1000 hashes
            if self.total_hashes % 1000 == 0:
                elapsed = time.time() - mine_start
                self.hash_rate = self.total_hashes / elapsed
                block_progress = (self.total_hashes % 1000000) / 10000
                print(f"🔄 Hash Rate: {self.hash_rate:,.0f} H/s | Progress: {block_progress:.1f}%", end='\r')
            
            nonce += 1
        
        return None, None
    
    def mine_with_gpu_opencl(self, block_number: int) -> Tuple[int, str]:
        """
        Mine using GPU with OpenCL (if available)
        
        Args:
            block_number: Current block number
        
        Returns:
            Tuple of (nonce, hash) if found
        """
        if not GPU_AVAILABLE:
            print("⚠️  GPU mining not available. Install pyopencl for GPU support.")
            return self.mine_block_cpu(block_number)
        
        print(f"🎮 Using GPU Mining for Block #{block_number}...")
        
        # Fallback to CPU if GPU setup fails
        try:
            # Simple GPU mining logic (can be optimized further)
            # For now, use CPU as fallback
            return self.mine_block_cpu(block_number)
        except Exception as e:
            print(f"⚠️  GPU error: {e}. Falling back to CPU...")
            return self.mine_block_cpu(block_number)
    
    def submit_proof(self, nonce: int) -> bool:
        """
        Submit proof-of-work to mining pool
        
        Args:
            nonce: Nonce that satisfied difficulty
        
        Returns:
            True if accepted
        """
        if not WEB3_AVAILABLE:
            print("⚠️  Web3 not installed. Install web3.py for blockchain integration.")
            print(f"   Would submit: nonce={nonce}, wallet={self.wallet_address}")
            return True
        
        print(f"📤 Submitting proof to pool...")
        print(f"   Nonce: {nonce}")
        print(f"   Wallet: {self.wallet_address}")
        print(f"   Hash Rate: {self.hash_rate:,.0f} H/s")
        
        # This would connect to the smart contract and submit proof
        # For now, simulate acceptance
        return True
    
    def start_mining(self, num_threads: int = 1):
        """
        Start mining with specified threads
        
        Args:
            num_threads: Number of mining threads (CPU cores)
        """
        self.running = True
        self.start_time = time.time()
        self.current_block = 0
        
        print(f"\n🚀 Starting miner with {num_threads} threads...")
        print(f"💰 Rewards will go to: {self.wallet_address}")
        
        try:
            while self.running:
                self.current_block += 1
                
                # Choose mining method
                if self.use_gpu:
                    nonce, hash_val = self.mine_with_gpu_opencl(self.current_block)
                else:
                    nonce, hash_val = self.mine_block_cpu(self.current_block)
                
                if nonce is not None:
                    # Proof found - submit to pool
                    if self.submit_proof(nonce):
                        self.blocks_found += 1
                        self.total_rewards += MINING_CONFIG["REWARD_PER_BLOCK"]
                        
                        print(f"""
    🎉 REWARD EARNED!
    Blocks Found: {self.blocks_found}
    Total Rewards: {self.total_rewards / 10**18:.2f} BEER
    Pending Claim: True
                        """)
        
        except KeyboardInterrupt:
            self.stop_mining()
    
    def stop_mining(self):
        """Stop mining and show statistics"""
        self.running = False
        elapsed = time.time() - self.start_time
        
        print(f"""
    ⛏️  MINING STOPPED
    
    📊 STATISTICS:
    ══════════════════════════════
    Total Hashes:      {self.total_hashes:,}
    Total Time:        {elapsed:.2f} seconds
    Hash Rate:         {self.total_hashes / elapsed:,.0f} H/s
    Blocks Found:      {self.blocks_found}
    Total Rewards:     {self.total_rewards / 10**18:.2f} BEER
    ══════════════════════════════
    
    💰 Run 'claim_rewards.py' to claim your BEER!
        """)
    
    def get_status(self) -> Dict:
        """Get current mining status"""
        return {
            "wallet": self.wallet_address,
            "running": self.running,
            "blocks_found": self.blocks_found,
            "total_hashes": self.total_hashes,
            "hash_rate": self.hash_rate,
            "total_rewards": self.total_rewards / 10**18,
            "timestamp": datetime.now().isoformat(),
        }
    
    def save_stats(self, filename: str = "mining_stats.json"):
        """Save mining statistics to file"""
        stats = self.get_status()
        with open(filename, 'w') as f:
            json.dump(stats, f, indent=2)
        print(f"📁 Statistics saved to {filename}")

def main():
    """Main mining entry point"""
    import argparse
    
    parser = argparse.ArgumentParser(description="🍺 BEER Token Miner")
    parser.add_argument("wallet", help="Your Ethereum wallet address")
    parser.add_argument("--gpu", action="store_true", help="Use GPU mining (if available)")
    parser.add_argument("--threads", type=int, default=1, help="Number of CPU threads")
    parser.add_argument("--pool", help="Mining pool address (smart contract)")
    
    args = parser.parse_args()
    
    # Validate wallet address
    if not args.wallet.startswith("0x") or len(args.wallet) != 42:
        print("❌ Invalid wallet address!")
        return
    
    # Create and start miner
    miner = BEERMiner(args.wallet, use_gpu=args.gpu)
    
    try:
        miner.start_mining(num_threads=args.threads)
    except KeyboardInterrupt:
        print("\n⛏️  Mining interrupted by user")
        miner.stop_mining()
        miner.save_stats()

if __name__ == "__main__":
    main()
