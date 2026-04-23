#!/usr/bin/env python3
"""
🍺 BEER Mining Pool - Monitoring & Statistics
Real-time mining pool statistics dashboard
"""

import json
import time
from datetime import datetime
from typing import Dict, List
import os

try:
    from web3 import Web3
    WEB3_AVAILABLE = True
except ImportError:
    WEB3_AVAILABLE = False

# ====== POOL CONFIGURATION ======
POOL_ADDRESS = None  # Set via argument or config
BEER_TOKEN_ADDRESS = "0xFB36aC3c58d10a2393CEef471C5a15E438e0787d"
RPC_URL = "https://polygon-rpc.com"

POOL_ABI = json.loads('''[
    {
        "inputs": [],
        "name": "getPoolStats",
        "outputs": [{"internalType": "uint256[]", "name": "", "type": "uint256[]"}],
        "stateMutability": "view",
        "type": "function"
    },
    {
        "inputs": [{"internalType": "uint256", "name": "index", "type": "uint256"}],
        "name": "getMiningRecord",
        "outputs": [
            {"internalType": "address", "name": "miner", "type": "address"},
            {"internalType": "uint256", "name": "blockNumber", "type": "uint256"},
            {"internalType": "uint256", "name": "hashRate", "type": "uint256"},
            {"internalType": "uint256", "name": "reward", "type": "uint256"},
            {"internalType": "uint256", "name": "timestamp", "type": "uint256"}
        ],
        "stateMutability": "view",
        "type": "function"
    },
    {
        "inputs": [],
        "name": "getMiningHistoryLength",
        "outputs": [{"internalType": "uint256", "name": "", "type": "uint256"}],
        "stateMutability": "view",
        "type": "function"
    }
]''')

class PoolMonitor:
    """Monitor mining pool statistics"""
    
    def __init__(self, pool_address: str):
        """Initialize pool monitor"""
        self.pool_address = Web3.to_checksum_address(pool_address)
        self.w3 = Web3(Web3.HTTPProvider(RPC_URL))
        
        if not self.w3.is_connected():
            print("❌ Cannot connect to RPC!")
            return
        
        self.pool_contract = self.w3.eth.contract(
            address=self.pool_address,
            abi=POOL_ABI
        )
        
        self.start_time = time.time()
        print(f"""
        ╔════════════════════════════════════════╗
        ║   📊 BEER MINING POOL MONITOR          ║
        ║   Real-time Statistics Dashboard       ║
        ╚════════════════════════════════════════╝
        
        ⛓️  Pool Address: {pool_address}
        🔗 Network: Polygon (137)
        📡 RPC: {RPC_URL}
        """)
    
    def get_pool_stats(self) -> Dict:
        """Get current pool statistics"""
        try:
            stats = self.pool_contract.functions.getPoolStats().call()
            
            return {
                "block_number": stats[0],
                "active_miners": stats[1],
                "total_mines": stats[2],
                "total_rewards": stats[3] / 10**18,
                "timestamp": datetime.now().isoformat(),
                "uptime_seconds": time.time() - self.start_time
            }
        except Exception as e:
            print(f"❌ Error fetching stats: {e}")
            return None
    
    def get_recent_blocks(self, count: int = 10) -> List[Dict]:
        """Get recent mined blocks"""
        try:
            history_length = self.pool_contract.functions.getMiningHistoryLength().call()
            
            blocks = []
            start_idx = max(0, history_length - count)
            
            for i in range(start_idx, history_length):
                record = self.pool_contract.functions.getMiningRecord(i).call()
                
                blocks.append({
                    "index": i,
                    "miner": record[0],
                    "block": record[1],
                    "hash_rate": record[2],
                    "reward": record[3] / 10**18,
                    "timestamp": datetime.fromtimestamp(record[4]).isoformat()
                })
            
            return blocks
        except Exception as e:
            print(f"❌ Error fetching blocks: {e}")
            return []
    
    def get_top_miners(self, count: int = 10) -> List[Dict]:
        """Get top miners by reward"""
        try:
            history_length = self.pool_contract.functions.getMiningHistoryLength().call()
            
            # Aggregate rewards by miner
            miner_rewards = {}
            miner_blocks = {}
            
            for i in range(history_length):
                record = self.pool_contract.functions.getMiningRecord(i).call()
                miner = record[0]
                reward = record[3] / 10**18
                
                if miner not in miner_rewards:
                    miner_rewards[miner] = 0
                    miner_blocks[miner] = 0
                
                miner_rewards[miner] += reward
                miner_blocks[miner] += 1
            
            # Sort by rewards
            sorted_miners = sorted(
                miner_rewards.items(),
                key=lambda x: x[1],
                reverse=True
            )[:count]
            
            return [
                {
                    "address": addr,
                    "total_rewards": rewards,
                    "blocks_found": miner_blocks[addr],
                    "avg_reward": rewards / miner_blocks[addr]
                }
                for addr, rewards in sorted_miners
            ]
        except Exception as e:
            print(f"❌ Error fetching top miners: {e}")
            return []
    
    def display_dashboard(self):
        """Display real-time monitoring dashboard"""
        try:
            while True:
                # Clear screen
                os.system('cls' if os.name == 'nt' else 'clear')
                
                # Get stats
                stats = self.get_pool_stats()
                if not stats:
                    continue
                
                # Display header
                print(f"""
╔════════════════════════════════════════════════════════════╗
║           🍺 BEER MINING POOL STATISTICS                   ║
║           Real-time Monitoring Dashboard                   ║
╚════════════════════════════════════════════════════════════╝

📊 POOL STATISTICS:
─────────────────────────────────────────────────────────────
Block Number:        {stats['block_number']}
Active Miners:       {stats['active_miners']}
Total Blocks Mined:  {stats['total_mines']}
Total Rewards:       {stats['total_rewards']:.2f} BEER
Pool Uptime:         {stats['uptime_seconds']/60:.1f} minutes
Last Updated:        {stats['timestamp']}

📈 RECENT BLOCKS (Last 5):
─────────────────────────────────────────────────────────────""")
                
                recent = self.get_recent_blocks(5)
                for block in recent:
                    miner_short = f"{block['miner'][:10]}...{block['miner'][-6:]}"
                    print(f"  Block #{block['block']:4d} | {miner_short} | "
                          f"{block['reward']:7.2f} BEER | {block['hash_rate']} H/s")
                
                # Display top miners
                print(f"\n🏆 TOP MINERS:
─────────────────────────────────────────────────────────────")
                
                top_miners = self.get_top_miners(5)
                for idx, miner in enumerate(top_miners, 1):
                    miner_short = f"{miner['address'][:10]}...{miner['address'][-6:]}"
                    print(f"  #{idx} {miner_short} | "
                          f"Reward: {miner['total_rewards']:.2f} BEER | "
                          f"Blocks: {miner['blocks_found']}")
                
                print(f"\n💾 STATUS:
─────────────────────────────────────────────────────────────
✅ Connected to {RPC_URL}
🔄 Refreshing every 10 seconds... (Press Ctrl+C to stop)
")
                
                time.sleep(10)
        
        except KeyboardInterrupt:
            print("\n\n❌ Monitoring stopped.")
        except Exception as e:
            print(f"❌ Error: {e}")
    
    def export_statistics(self, filename: str = "pool_stats.json"):
        """Export pool statistics to JSON file"""
        try:
            stats = self.get_pool_stats()
            recent = self.get_recent_blocks(20)
            top_miners = self.get_top_miners(10)
            
            export_data = {
                "pool_stats": stats,
                "recent_blocks": recent,
                "top_miners": top_miners,
                "exported_at": datetime.now().isoformat()
            }
            
            with open(filename, 'w') as f:
                json.dump(export_data, f, indent=2)
            
            print(f"✅ Statistics exported to {filename}")
        except Exception as e:
            print(f"❌ Export error: {e}")

def main():
    """Main entry point"""
    import argparse
    
    parser = argparse.ArgumentParser(description="🍺 BEER Mining Pool Monitor")
    parser.add_argument("pool_address", help="Mining pool contract address")
    parser.add_argument("--mode", choices=["dashboard", "export", "stats"], 
                       default="dashboard",
                       help="Monitoring mode")
    parser.add_argument("--output", default="pool_stats.json",
                       help="Output file for export mode")
    
    args = parser.parse_args()
    
    # Validate address
    if not args.pool_address.startswith("0x") or len(args.pool_address) != 42:
        print("❌ Invalid pool address!")
        return
    
    # Create monitor
    monitor = PoolMonitor(args.pool_address)
    
    if args.mode == "dashboard":
        monitor.display_dashboard()
    elif args.mode == "stats":
        stats = monitor.get_pool_stats()
        print(json.dumps(stats, indent=2))
    elif args.mode == "export":
        monitor.export_statistics(args.output)

if __name__ == "__main__":
    main()
