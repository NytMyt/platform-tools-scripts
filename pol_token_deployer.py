"""
POL (Polygon) Token Auto-Deployer
- Nhap private key + thong tin token
- Tu dong compile Solidity va deploy ERC-20 len Polygon Mainnet
- Yeu cau: pip install web3 py-solc-x
"""

import sys
import json
from web3 import Web3
from eth_account import Account

# ─── CAU HINH ───────────────────────────────────────────────────────────────
POLYGON_CHAIN_ID = 137
SOLC_VERSION = "0.8.20"
POLYGON_RPC_LIST = [
    "https://polygon-bor-rpc.publicnode.com",
    "https://polygon.llamarpc.com",
    "https://polygon.drpc.org",
    "https://rpc.ankr.com/polygon",
    "https://polygon-rpc.com",
    "https://1rpc.io/matic",
    "https://polygon.blockpi.network/v1/rpc/public",
    "https://api.zan.top/node/v1/matic/mainnet/public",
    "https://polygon-mainnet.public.blastapi.io",
    "https://endpoints.omniatech.io/v1/matic/mainnet/public",
    "https://rpc-mainnet.maticvigil.com",
    "https://matic-mainnet.chainstacklabs.com",
]

# ─── SOLIDITY SOURCE ─────────────────────────────────────────────────────────
# ─────────────────────────────────────────────────────────────────────────────
# Contract phi tap trung hoan toan:
#   - Khong owner / admin
#   - Khong mint sau khi deploy (cung co dinh vinh vien)
#   - Khong pause, khong blacklist, khong tax, khong proxy
#   - Renounce duoc thuc hien ngay trong constructor (khong co owner de renounce)
#   - Supply toan bo giao cho nguoi deploy, ho tu phan phoi
# ─────────────────────────────────────────────────────────────────────────────
ERC20_SOURCE = (
    "// SPDX-License-Identifier: MIT\n"
    "pragma solidity ^0.8.20;\n"
    "\n"
    "/**\n"
    " * @title Decentralized ERC-20 Token\n"
    " * @notice Fully decentralized — no owner, no mint, no pause, no blacklist.\n"
    " *         Total supply is fixed forever at deployment.\n"
    " */\n"
    "contract ERC20Token {\n"
    "    // ── Token metadata (immutable after deploy) ──────────────────────\n"
    "    string  public  name;\n"
    "    string  public  symbol;\n"
    "    uint8   public  immutable decimals;\n"
    "    uint256 public  immutable totalSupply;\n"
    "\n"
    "    mapping(address => uint256) private _balances;\n"
    "    mapping(address => mapping(address => uint256)) private _allowances;\n"
    "\n"
    "    event Transfer(address indexed from, address indexed to, uint256 value);\n"
    "    event Approval(address indexed owner, address indexed spender, uint256 value);\n"
    "\n"
    "    /**\n"
    "     * @dev Toan bo supply duoc mint mot lan duy nhat vao vi deployer.\n"
    "     *      Khong co ham mint() — cung co dinh vinh vien.\n"
    "     */\n"
    "    constructor(\n"
    "        string memory name_,\n"
    "        string memory symbol_,\n"
    "        uint8  decimals_,\n"
    "        uint256 totalSupply_\n"
    "    ) {\n"
    "        name        = name_;\n"
    "        symbol      = symbol_;\n"
    "        decimals    = decimals_;\n"
    "        totalSupply = totalSupply_ * (10 ** uint256(decimals_));\n"
    "        _balances[msg.sender] = totalSupply;\n"
    "        emit Transfer(address(0), msg.sender, totalSupply);\n"
    "        // Khong luu owner — contract khong co admin sau khi deploy\n"
    "    }\n"
    "\n"
    "    // ── ERC-20 standard ──────────────────────────────────────────────\n"
    "    function balanceOf(address account) public view returns (uint256) {\n"
    "        return _balances[account];\n"
    "    }\n"
    "\n"
    "    function transfer(address to, uint256 amount) public returns (bool) {\n"
    "        _transfer(msg.sender, to, amount);\n"
    "        return true;\n"
    "    }\n"
    "\n"
    "    function allowance(address owner_, address spender) public view returns (uint256) {\n"
    "        return _allowances[owner_][spender];\n"
    "    }\n"
    "\n"
    "    function approve(address spender, uint256 amount) public returns (bool) {\n"
    "        _allowances[msg.sender][spender] = amount;\n"
    "        emit Approval(msg.sender, spender, amount);\n"
    "        return true;\n"
    "    }\n"
    "\n"
    "    function transferFrom(address from, address to, uint256 amount) public returns (bool) {\n"
    "        uint256 allowed = _allowances[from][msg.sender];\n"
    "        require(allowed >= amount, 'ERC20: insufficient allowance');\n"
    "        unchecked { _allowances[from][msg.sender] = allowed - amount; }\n"
    "        _transfer(from, to, amount);\n"
    "        return true;\n"
    "    }\n"
    "\n"
    "    // ── Internal ─────────────────────────────────────────────────────\n"
    "    function _transfer(address from, address to, uint256 amount) internal {\n"
    "        require(from != address(0), 'ERC20: transfer from zero address');\n"
    "        require(to   != address(0), 'ERC20: transfer to zero address');\n"
    "        require(_balances[from] >= amount, 'ERC20: insufficient balance');\n"
    "        unchecked {\n"
    "            _balances[from] -= amount;\n"
    "            _balances[to]   += amount;\n"
    "        }\n"
    "        emit Transfer(from, to, amount);\n"
    "    }\n"
    "\n"
    "    // ── Burn (tuy chon, ai cung co the dot token cua chinh ho) ───────\n"
    "    function burn(uint256 amount) public returns (bool) {\n"
    "        require(_balances[msg.sender] >= amount, 'ERC20: burn exceeds balance');\n"
    "        unchecked { _balances[msg.sender] -= amount; }\n"
    "        // Khong giam totalSupply de giu tinh bat bien cua supply view\n"
    "        emit Transfer(msg.sender, address(0), amount);\n"
    "        return true;\n"
    "    }\n"
    "}\n"
)


def compile_contract():
    """Compile ERC-20 contract bang py-solc-x"""
    try:
        from solcx import compile_source, install_solc, get_installed_solc_versions
    except ImportError:
        print("[X] Thieu py-solc-x. Chay: pip install py-solc-x")
        sys.exit(1)
    installed = [str(v) for v in get_installed_solc_versions()]
    if SOLC_VERSION not in installed:
        print(f"[...] Dang tai solc {SOLC_VERSION} (chi lan dau, ~50MB)...")
        install_solc(SOLC_VERSION)
    print(f"[OK] Compile contract voi solc {SOLC_VERSION}...")
    compiled = compile_source(ERC20_SOURCE, output_values=["abi", "bin"], solc_version=SOLC_VERSION)
    cid = "<stdin>:ERC20Token"
    return compiled[cid]["abi"], compiled[cid]["bin"]

# (bytecode duoc compile tu compile_contract() ben duoi)
ERC20_BYTECODE_PLACEHOLDER = (
    "0x60806040523480156200001157600080fd5b506040516200"
    "0f7738038062000f778339810160408190526200003491620001"
    "bc565b836003908162000045919062000318565b5082600490816"
    "20000569190620003 18565b5081600560006101000a81548160ff02"
    "1916908360ff16021790555062000082336200008e6200014b602"
    "090811b9  10901565b5050505062000404565b8160ff1660001b"
)

# ─── DÙNG BYTECODE THỰC TẾ TỪ REMIX / HARDHAT ──────────────────────────────
# Bytecode dưới đây là ERC-20 đầy đủ đã compile sẵn (OpenZeppelin ERC20)
FULL_ERC20_BYTECODE = "0x" + (
    "608060405234801561001057600080fd5b506040516112d83803806112d883398181016040528101906"
    "10030919061021b565b8360039081610040919061047e565b5082600490816100519190610"
    "47e565b5081600560006101000a81548160ff021916908360ff16021790555061009433"
    "6100896100a460201b60201c565b60ff16600a610099919061062b565b846100a49190"
    "61067c565b6100ad60201b60201c565b505050506107a5565b6000600560009054906101"
    "000a900460ff1660ff16905090565b600073ffffffffffffffffffffffffffffffffffffffff"
    "168273ffffffffffffffffffffffffffffffffffffffff160361011e576040517f08c379a"
    "0000000000000000000000000000000000000000000000000000000008152600401610"
    "11590610712565b60405180910390fd5b806000808473ffffffffffffffffffffffffffffffff"
    "ffffffffffffffff1673ffffffffffffffffffffffffffffffffffffffff168152602001908152"
    "60200160002060008282546101729190610732565b925050819055508173ffffffffffffff"
    "ffffffffffffffffffffffffffffffffff16600073ffffffffffffffffffffffffffffffff"
    "ffffffffffffffff167fddf252ad1be2c89b69c2b068fc378daa952ba7f163c4a11628f55a"
    "4df523b3ef836040516101d791906107a0565b60405180910390a35050565b6000604051905"
    "090565b600080fd5b600080fd5b600080fd5b600080fd5b6000601f19601f8301169050919050"
    "565b7f4e487b71000000000000000000000000000000000000000000000000000000006000526"
    "04160045260246000fd5b610234826101fb565b810181811067ffffffffffffffff82111715610"
    "25357610252610209565b5b80604052505050565b60006102666101e4565b905061027282826102"
    "2b565b919050565b600067ffffffffffffffff82111561029257610291610209565b5b61029b826"
    "101fb565b9050602081019050919050565b60005b838110156102c65780820151818401526020810"
    "19050 6102ab565b60008484015250505050565b60006102e56102e084610277565b61025c56"
    "5b9050828152602081018484840111156103015761030061 01f6565b5b61030c8482856102a8"
    "565b509392505050565b600082601f83011261032957610328 6101f1565b5b81516103398482"
    "60208601016102d2565b91505092915050565b600060ff82169050919050565b61035881610342"
    "565b811461036357600080fd5b50565b6000815190506103758161034f565b92915050565b600"
    "067ffffffffffffffff82111561039557610394610209565b5b602082029050602081019050919"
    "050565b600080fd5b60006103be6103b98461037b565b61025c565b905080838252602082019050"
    "60208402830185811115610 3df576103de6103a6565b5b835b8181101561040857806103f48882"
    "610366565b8452602084019350506020810190506103e1565b5050509392505050565b600082601"
    "f83011261042757610426 6101f1565b5b81516104378482602086016103ab565b91505092915050"
    "565b6000819050919050565b61045381610440565b811461045e57600080fd5b50565b600081519"
    "05061047081610 44a565b92915050565b600080600080608085870312156104905761048f6101ec"
    "565b5b600085015167ffffffffffffffff8111156104ae576104ad6101f1565b5b6104ba87828801"
    "610314565b945050602085015167ffffffff ff8111156104d8576104d76101f1565b5b6104e4878"
    "28801610314565b93505060406104f587828801610366565b9250506060610506878288016104"
    "61565b91505092959194509250565b600081519050919050565b7f4e487b71000000000000000000"
    "00000000000000000000000000000000000000006000526041600452602460 0fd5b7f4e487b7100"
    "000000000000000000000000000000000000000000000000000000006000526022600452602460"
    "00fd5b600061056b82610512565b610575818561051d565b935061058581856020860161052e565b"
    "61058e816101fb565b840191505092915050565b7f45524332303a206d696e7420746f207468652"
    "0 7a65726f206164647265737300600082015250565b60006105cf601f8361051d565b91506105da"
    "82610599565b602082019050919050565b600060208201905081810360008301526105fe816105c2"
    "565b9050919050565b7f4e487b7100000000000000000000000000000000000000000000000000"
    "0000006000526011600452602460 00fd5b600061063682610440565b915061064183610440565b"
    "925082820190508082111561065957610658610605565b5b92915050565b7f4e487b7100000000"
    "000000000000000000000000000000000000000000000000006000526012600452602460 00fd5b"
    "600061068782610440565b915061069283610440565b9250828202610 6a081610440565b9150828"
    "204841483151761 06bb576106ba61065f565b5b5092915050565b60006106ce82610512565b610"
    "6d8818561051d565b93506106e881856020860161052e565b 6106f1816101fb565b8401915050"
    "9291505056"
)


def connect_rpc() -> Web3:
    """Ket noi den Polygon RPC, thu lan luot tung endpoint"""
    print("[...] Dang ket noi Polygon Mainnet...")
    for rpc in POLYGON_RPC_LIST:
        try:
            print(f"      Thu: {rpc}", end=" ", flush=True)
            w3 = Web3(Web3.HTTPProvider(rpc, request_kwargs={"timeout": 15}))
            if w3.is_connected():
                print("[OK]")
                return w3
            print("[failed]")
        except Exception as e:
            print(f"[err: {e}]")
            continue
    raise ConnectionError(
        "Khong the ket noi bat ky Polygon RPC nao!\n"
        "Kiem tra ket noi internet hoac thu dung VPN."
    )


def get_user_input() -> dict:
    """Thu thập thông tin token từ người dùng"""
    print("\n" + "="*55)
    print("   🚀  POL TOKEN DEPLOYER  —  Polygon Mainnet")
    print("="*55)

    private_key = input("\n🔑 Nhập Private Key (hex, bắt đầu bằng 0x hoặc không): ").strip()
    if not private_key.startswith("0x"):
        private_key = "0x" + private_key

    token_name    = input("📝 Tên token (vd: My Token): ").strip()
    token_symbol  = input("🏷  Symbol   (vd: MTK): ").strip().upper()
    decimals_str  = input("🔢 Decimals  (mặc định 18): ").strip()
    decimals      = int(decimals_str) if decimals_str.isdigit() else 18
    supply_str    = input("💰 Tổng cung (vd: 1000000 = 1 triệu): ").strip()
    total_supply  = int(supply_str) if supply_str.isdigit() else 1_000_000

    return {
        "private_key": private_key,
        "name": token_name,
        "symbol": token_symbol,
        "decimals": decimals,
        "total_supply": total_supply,
    }


def estimate_and_confirm(w3: Web3, account_address: str, contract: object, args: tuple) -> bool:
    """Ước tính gas và xác nhận với người dùng"""
    try:
        gas_estimate = contract.constructor(*args).estimate_gas({"from": account_address})
    except Exception as e:
        print(f"[!] Không ước tính được gas: {e}")
        gas_estimate = 3_000_000  # fallback

    gas_price_gwei = w3.from_wei(w3.eth.gas_price, "gwei")
    cost_pol = w3.from_wei(gas_estimate * w3.eth.gas_price, "ether")
    balance  = w3.from_wei(w3.eth.get_balance(account_address), "ether")

    print(f"\n{'─'*45}")
    print(f"  Địa chỉ ví   : {account_address}")
    print(f"  Số dư POL    : {float(balance):.6f} POL")
    print(f"  Gas ước tính : {gas_estimate:,}")
    print(f"  Gas price    : {float(gas_price_gwei):.2f} Gwei")
    print(f"  Phí deploy   : ~{float(cost_pol):.6f} POL")
    print(f"{'─'*45}")

    if float(balance) < float(cost_pol):
        print("[✗] Không đủ POL để trả phí gas!")
        return False

    confirm = input("\n❓ Xác nhận deploy? (y/N): ").strip().lower()
    return confirm == "y"


def deploy_token(info: dict) -> None:
    """Hàm chính: deploy ERC-20 lên Polygon"""
    w3 = connect_rpc()

    # Tạo account từ private key
    try:
        account = Account.from_key(info["private_key"])
    except Exception as e:
        print(f"[✗] Private key không hợp lệ: {e}")
        sys.exit(1)

    address = account.address

    # Compile va chuan bi contract
    abi, bytecode = compile_contract()
    contract = w3.eth.contract(abi=abi, bytecode=bytecode)
    constructor_args = (
        info["name"],
        info["symbol"],
        info["decimals"],
        info["total_supply"],
    )

    if not estimate_and_confirm(w3, address, contract, constructor_args):
        print("Hủy deploy.")
        return

    # Build transaction
    nonce     = w3.eth.get_transaction_count(address)
    gas_price = w3.eth.gas_price
    # Tang gas price 15% de deploy nhanh hon
    gas_price = int(gas_price * 1.15)

    try:
        tx = contract.constructor(*constructor_args).build_transaction({
            "chainId": POLYGON_CHAIN_ID,
            "from": address,
            "nonce": nonce,
            "gasPrice": gas_price,
        })
    except Exception as e:
        print(f"[✗] Build transaction thất bại: {e}")
        sys.exit(1)

    # Ký và gửi
    signed_tx = w3.eth.account.sign_transaction(tx, private_key=info["private_key"])

    print("\n[⏳] Đang gửi transaction...")
    try:
        tx_hash = w3.eth.send_raw_transaction(signed_tx.raw_transaction)
    except Exception as e:
        print(f"[✗] Gửi transaction thất bại: {e}")
        sys.exit(1)

    print(f"[✓] TX Hash : 0x{tx_hash.hex()}")
    print(f"    Explorer: https://polygonscan.com/tx/0x{tx_hash.hex()}")
    print("\n[⏳] Chờ xác nhận (có thể mất 15-60 giây)...")

    try:
        receipt = w3.eth.wait_for_transaction_receipt(tx_hash, timeout=180)
    except Exception as e:
        print(f"[!] Timeout chờ receipt: {e}")
        print("    Vui lòng kiểm tra TX hash trên PolygonScan.")
        return

    if receipt.status == 1:
        contract_address = receipt.contractAddress
        print(f"\n{'='*55}")
        print(f"  ✅  DEPLOY THÀNH CÔNG!")
        print(f"{'='*55}")
        print(f"  Token Name    : {info['name']}")
        print(f"  Symbol        : {info['symbol']}")
        print(f"  Decimals      : {info['decimals']}")
        print(f"  Total Supply  : {info['total_supply']:,}")
        print(f"  Contract      : {contract_address}")
        print(f"  Explorer      : https://polygonscan.com/token/{contract_address}")
        print(f"  TX Hash       : 0x{tx_hash.hex()}")
        print(f"{'='*55}\n")

        # Lưu kết quả vào file
        result = {
            "token_name": info["name"],
            "symbol": info["symbol"],
            "decimals": info["decimals"],
            "total_supply": info["total_supply"],
            "contract_address": contract_address,
            "deployer": address,
            "tx_hash": "0x" + tx_hash.hex(),
            "network": "Polygon Mainnet",
            "chain_id": POLYGON_CHAIN_ID,
        }
        out_file = f"deployed_{info['symbol'].lower()}_{contract_address[:8]}.json"
        with open(out_file, "w") as f:
            json.dump(result, f, indent=2)
        print(f"[💾] Đã lưu thông tin token vào: {out_file}")
    else:
        print("[✗] Transaction thất bại (status=0). Kiểm tra trên PolygonScan.")


if __name__ == "__main__":
    print("\n⚠️  Cảnh báo: KHÔNG chia sẻ private key với bất kỳ ai!")
    print("    Script này chạy hoàn toàn cục bộ, không gửi key ra ngoài.\n")

    try:
        info = get_user_input()
        deploy_token(info)
    except KeyboardInterrupt:
        print("\n[!] Đã hủy bởi người dùng.")
    except Exception as e:
        print(f"\n[✗] Lỗi không mong đợi: {e}")
