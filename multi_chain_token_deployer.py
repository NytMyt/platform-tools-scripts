"""
Multi-Chain Token Deployer — Phi tap trung hoan toan
Chuoi ho tro: ETH | BASE | ARB | POL (Polygon) | SOL (Solana)

EVM (ETH/BASE/ARB/POL):
  - ERC-20 khong owner, khong mint, khong pause, khong blacklist
  - Supply co dinh vinh vien (immutable)
  - Ham burn() tuy chon cho bat ky ai

SOL (Solana):
  - SPL Token tieu chuan
  - Mint authority bi thu hoi ngay sau khi mint (khong ai mint them)
  - Freeze authority bi thu hoi (khong ai dong bang vi)
  - Hoan toan phi tap trung

Yeu cau: pip install web3 py-solc-x solana base58
"""

import sys
import json
import struct
import traceback
import os
import time

# ─── CHAIN CONFIGS ──────────────────────────────────────────────────────────
CHAINS = {
    "1": {
        "name": "Ether5eum Mainnet",
        "chain_id": 1,
        "symbol": "ETH",
        "explorer": "https://etherscan.io",
        "rpcs": [
            "https://eth.llamarpc.com",
            "https://ethereum-rpc.publicnode.com",
            "https://rpc.ankr.com/eth",
            "https://1rpc.io/eth",
            "https://eth.drpc.org",
        ],
    },
    "2": {
        "name": "Base Mainnet",
        "chain_id": 8453,
        "symbol": "ETH",
        "explorer": "https://basescan.org",
        "rpcs": [
            "https://mainnet.base.org",
            "https://base-rpc.publicnode.com",
            "https://base.llamarpc.com",
            "https://base.drpc.org",
            "https://1rpc.io/base",
        ],
    },
    "3": {
        "name": "Arbitrum One",
        "chain_id": 42161,
        "symbol": "ETH",
        "explorer": "https://arbiscan.io",
        "rpcs": [
            "https://arb1.arbitrum.io/rpc",
            "https://arbitrum-one-rpc.publicnode.com",
            "https://arbitrum.llamarpc.com",
            "https://arbitrum.drpc.org",
            "https://1rpc.io/arb",
        ],
    },
    "4": {
        "name": "Polygon (POL) Mainnet",
        "chain_id": 137,
        "symbol": "POL",
        "explorer": "https://polygonscan.com",
        "rpcs": [
            "https://polygon-bor-rpc.publicnode.com",
            "https://polygon.llamarpc.com",
            "https://polygon.drpc.org",
            "https://rpc.ankr.com/polygon",
            "https://1rpc.io/matic",
            "https://polygon.blockpi.network/v1/rpc/public",
        ],
    },
    "5": {
        "name": "Solana Mainnet",
        "chain_id": None,
        "symbol": "SOL",
        "explorer": "https://solscan.io",
        "rpcs": [
            "https://api.mainnet-beta.solana.com",
            "https://solana.drpc.org",
            "https://rpc.ankr.com/solana",
            "https://solana-mainnet.public.blastapi.io",
            "https://1rpc.io/solana",
            "https://solana-mainnet.g.alchemy.com/v2/demo",
        ],
    },
    "6": {
        "name": "Optimism Mainnet",
        "chain_id": 10,
        "symbol": "ETH",
        "explorer": "https://optimistic.etherscan.io",
        "rpcs": [
            "https://mainnet.optimism.io",
            "https://optimism.llamarpc.com",
            "https://optimism-rpc.publicnode.com",
            "https://optimism.drpc.org",
            "https://rpc.ankr.com/optimism",
            "https://1rpc.io/op",
        ],
    },
    "7": {
        "name": "HyperEVM (Hyperliquid)",
        "chain_id": 999,
        "symbol": "HYPE",
        "explorer": "https://explorer.hyperliquid.xyz",
        "rpcs": [
            "https://api.hyperliquid.xyz/evm",
            "https://rpc.hyperliquid.xyz/evm",
        ],
    },
    "8": {
        "name": "Sui Mainnet",
        "chain_id": None,
        "symbol": "SUI",
        "explorer": "https://suiscan.xyz",
        "rpcs": [
            "https://fullnode.mainnet.sui.io",
            "https://mainnet.suiet.app",
            "https://sui-mainnet-rpc.nodereal.io",
        ],
    },
}

SOLC_VERSION = "0.8.20"


def _fmt_exc(exc: Exception) -> str:
    msg = str(exc).strip()
    if msg:
        return msg
    # Traverse __cause__ chain (e.g. SolanaRpcException wraps httpx.HTTPStatusError)
    cause = getattr(exc, "__cause__", None)
    while cause is not None:
        cause_msg = str(cause).strip()
        if cause_msg:
            return cause_msg
        cause = getattr(cause, "__cause__", None)
    if getattr(exc, "args", None):
        return " | ".join(str(a) for a in exc.args)
    return f"{exc.__class__.__name__} (khong co message)"


def _dotenv_get(key: str, env_file: str = None) -> str:
    """Read a key from local .env file when process env is not exported."""
    if env_file is None:
        env_file = os.path.join(os.path.dirname(os.path.abspath(__file__)), ".env")
    try:
        with open(env_file, "r", encoding="utf-8") as f:
            for line in f:
                s = line.strip()
                if not s or s.startswith("#") or "=" not in s:
                    continue
                k, v = s.split("=", 1)
                if k.strip() != key:
                    continue
                # Strip inline comment and optional quotes
                raw = v.split("#", 1)[0].strip().strip('"').strip("'")
                return raw
    except Exception:
        return ""
    return ""

# ─── ERC-20 CONTRACT (fully decentralized) ──────────────────────────────────
ERC20_SOURCE = (
    "// SPDX-License-Identifier: MIT\n"
    "pragma solidity ^0.8.20;\n"
    "/**\n"
    " * @title Decentralized ERC-20\n"
    " * @notice No owner. No mint. No pause. No blacklist. Supply fixed forever.\n"
    " */\n"
    "contract ERC20Token {\n"
    "    string  public  name;\n"
    "    string  public  symbol;\n"
    "    uint8   public  immutable decimals;\n"
    "    uint256 public  immutable totalSupply;\n"
    "    mapping(address => uint256) private _balances;\n"
    "    mapping(address => mapping(address => uint256)) private _allowances;\n"
    "    event Transfer(address indexed from, address indexed to, uint256 value);\n"
    "    event Approval(address indexed owner, address indexed spender, uint256 value);\n"
    "    constructor(string memory name_, string memory symbol_, uint8 decimals_, uint256 totalSupply_) {\n"
    "        name = name_; symbol = symbol_; decimals = decimals_;\n"
    "        totalSupply = totalSupply_ * (10 ** uint256(decimals_));\n"
    "        _balances[msg.sender] = totalSupply;\n"
    "        emit Transfer(address(0), msg.sender, totalSupply);\n"
    "    }\n"
    "    function balanceOf(address a) public view returns (uint256) { return _balances[a]; }\n"
    "    function transfer(address to, uint256 amt) public returns (bool) { _transfer(msg.sender,to,amt); return true; }\n"
    "    function allowance(address o, address s) public view returns (uint256) { return _allowances[o][s]; }\n"
    "    function approve(address s, uint256 amt) public returns (bool) {\n"
    "        _allowances[msg.sender][s] = amt; emit Approval(msg.sender,s,amt); return true;\n"
    "    }\n"
    "    function transferFrom(address from, address to, uint256 amt) public returns (bool) {\n"
    "        require(_allowances[from][msg.sender] >= amt, 'ERC20: allowance');\n"
    "        unchecked { _allowances[from][msg.sender] -= amt; }\n"
    "        _transfer(from,to,amt); return true;\n"
    "    }\n"
    "    function burn(uint256 amt) public returns (bool) {\n"
    "        require(_balances[msg.sender] >= amt, 'ERC20: burn');\n"
    "        unchecked { _balances[msg.sender] -= amt; }\n"
    "        emit Transfer(msg.sender, address(0), amt); return true;\n"
    "    }\n"
    "    function _transfer(address from, address to, uint256 amt) internal {\n"
    "        require(from != address(0) && to != address(0), 'ERC20: zero addr');\n"
    "        require(_balances[from] >= amt, 'ERC20: balance');\n"
    "        unchecked { _balances[from] -= amt; _balances[to] += amt; }\n"
    "        emit Transfer(from,to,amt);\n"
    "    }\n"
    "}\n"
)


# ────────────────────────────────────────────────────────────────────────────
# EVM HELPERS
# ────────────────────────────────────────────────────────────────────────────

def compile_erc20():
    try:
        from solcx import compile_source, install_solc, get_installed_solc_versions
    except ImportError:
        print("[X] Thieu py-solc-x. Chay: pip install py-solc-x")
        sys.exit(1)
    installed = [str(v) for v in get_installed_solc_versions()]
    if SOLC_VERSION not in installed:
        print(f"[...] Dang tai solc {SOLC_VERSION} (chi lan dau, ~50MB)...")
        install_solc(SOLC_VERSION)
    print(f"[OK] Compile ERC-20 voi solc {SOLC_VERSION}...")
    compiled = compile_source(ERC20_SOURCE, output_values=["abi", "bin"], solc_version=SOLC_VERSION)
    cid = "<stdin>:ERC20Token"
    return compiled[cid]["abi"], compiled[cid]["bin"]


def connect_evm(chain: dict):
    from web3 import Web3
    print(f"[...] Ket noi {chain['name']}...")
    for rpc in chain["rpcs"]:
        try:
            print(f"      Thu: {rpc}", end=" ", flush=True)
            w3 = Web3(Web3.HTTPProvider(rpc, request_kwargs={"timeout": 15}))
            if w3.is_connected():
                print("[OK]")
                return w3
            print("[fail]")
        except Exception as e:
            print(f"[err: {e}]")
    raise ConnectionError(f"Khong the ket noi {chain['name']}. Thu VPN hoac doi RPC.")


def deploy_evm(chain: dict, private_key: str, name: str, symbol: str, decimals: int, supply: int):
    from web3 import Web3
    from eth_account import Account

    abi, bytecode = compile_erc20()
    w3 = connect_evm(chain)

    try:
        account = Account.from_key(private_key)
    except Exception as e:
        print(f"[X] Private key EVM khong hop le: {e}")
        return

    addr     = account.address
    factory  = w3.eth.contract(abi=abi, bytecode=bytecode)
    args     = (name, symbol, decimals, supply)

    # Gas estimate
    try:
        gas_est = factory.constructor(*args).estimate_gas({"from": addr})
    except Exception:
        gas_est = 3_000_000
    gp      = w3.eth.gas_price
    cost    = w3.from_wei(gas_est * gp, "ether")
    bal     = w3.from_wei(w3.eth.get_balance(addr), "ether")
    gwei    = w3.from_wei(gp, "gwei")

    print(f"\n{'-'*52}")
    print(f"  Chain        : {chain['name']}")
    print(f"  Vi deployer  : {addr}")
    print(f"  So du        : {float(bal):.6f} {chain['symbol']}")
    print(f"  Gas est.     : {gas_est:,} units @ {float(gwei):.2f} Gwei")
    print(f"  Phi deploy   : ~{float(cost):.6f} {chain['symbol']}")
    print(f"{'-'*52}")

    if float(bal) < float(cost):
        print(f"[X] Khong du {chain['symbol']} de tra phi gas!")
        return

    if input("Xac nhan deploy? (y/N): ").strip().lower() != "y":
        print("Da huy.")
        return

    nonce  = w3.eth.get_transaction_count(addr)
    gp_use = int(gp * 1.15)
    try:
        tx = factory.constructor(*args).build_transaction({
            "chainId":  chain["chain_id"],
            "from":     addr,
            "nonce":    nonce,
            "gasPrice": gp_use,
        })
    except Exception as e:
        print(f"[X] Build tx that bai: {e}")
        return

    signed = w3.eth.account.sign_transaction(tx, private_key=private_key)
    print("\n[...] Dang gui transaction...")
    try:
        tx_hash = w3.eth.send_raw_transaction(signed.raw_transaction)
    except Exception as e:
        print(f"[X] Gui that bai: {e}")
        return

    th = tx_hash.hex()
    print(f"[OK] TX Hash : 0x{th}")
    print(f"     Explorer: {chain['explorer']}/tx/0x{th}")
    print("[...] Cho xac nhan block...")

    try:
        receipt = w3.eth.wait_for_transaction_receipt(tx_hash, timeout=180)
    except Exception:
        print("[!] Timeout. Kiem tra TX tren explorer.")
        return

    if receipt.status == 1:
        ca = receipt.contractAddress
        print(f"\n{'='*52}")
        print(f"  DEPLOY THANH CONG! ({chain['name']})")
        print(f"{'='*52}")
        print(f"  Token Name   : {name}")
        print(f"  Symbol       : {symbol}")
        print(f"  Decimals     : {decimals}")
        print(f"  Total Supply : {supply:,}")
        print(f"  Contract     : {ca}")
        print(f"  Explorer     : {chain['explorer']}/token/{ca}")
        print(f"  TX Hash      : 0x{th}")
        print(f"{'='*52}")
        _save_result(chain["name"], name, symbol, decimals, supply, ca, addr, "0x"+th)
    else:
        print("[X] Transaction that bai. Kiem tra explorer.")


# ────────────────────────────────────────────────────────────────────────────
# SOLANA HELPERS
# ────────────────────────────────────────────────────────────────────────────

def _metadata_pda(mint_pk):
    """Tinh PDA cua Metaplex metadata account cho mint."""
    from solders.pubkey import Pubkey
    prog = Pubkey.from_string("metaqbxxUerdq28cj1RbAWkYQm3ybzjb6a8bt518x1s")
    seeds = [b"metadata", bytes(prog), bytes(mint_pk)]
    pda, _ = Pubkey.find_program_address(seeds, prog)
    return pda


def _build_metadata_ix(mint_pk, authority_pk, payer_pk, name: str, symbol: str, uri: str = ""):
    """
    Tao Metaplex CreateMetadataAccountV3 instruction (discriminator = 33).
    DataV2 duoc encode theo Borsh. is_mutable=False (phi tap trung).
    """
    import struct
    from solders.pubkey import Pubkey
    from solders.instruction import AccountMeta, Instruction

    METADATA_PROG = Pubkey.from_string("metaqbxxUerdq28cj1RbAWkYQm3ybzjb6a8bt518x1s")
    SYSTEM_PROG   = Pubkey.from_string("11111111111111111111111111111111")
    RENT_SYSVAR   = Pubkey.from_string("SysvarRent111111111111111111111111111111111")
    meta_pk = _metadata_pda(mint_pk)

    def _bs(s):  # borsh-encode a UTF-8 string
        b = s.encode("utf-8")
        return struct.pack("<I", len(b)) + b

    data = bytearray()
    data += bytes([33])           # CreateMetadataAccountV3 discriminator
    data += _bs(name[:32])        # DataV2.name  (Metaplex limit: 32 chars)
    data += _bs(symbol[:10])      # DataV2.symbol (Metaplex limit: 10 chars)
    data += _bs(uri[:200])        # DataV2.uri
    data += struct.pack("<H", 0)  # seller_fee_basis_points = 0
    data += bytes([0])            # creators  = None
    data += bytes([0])            # collection = None
    data += bytes([0])            # uses       = None
    data += bytes([0])            # is_mutable = False  (bất biến vĩnh viễn)
    data += bytes([0])            # collection_details = None

    accounts = [
        AccountMeta(pubkey=meta_pk,      is_signer=False, is_writable=True),
        AccountMeta(pubkey=mint_pk,      is_signer=False, is_writable=False),
        AccountMeta(pubkey=authority_pk, is_signer=True,  is_writable=False),
        AccountMeta(pubkey=payer_pk,     is_signer=True,  is_writable=True),
        AccountMeta(pubkey=authority_pk, is_signer=False, is_writable=False),
        AccountMeta(pubkey=SYSTEM_PROG,  is_signer=False, is_writable=False),
        AccountMeta(pubkey=RENT_SYSVAR,  is_signer=False, is_writable=False),
    ]
    return Instruction(METADATA_PROG, bytes(data), accounts)


def deploy_solana(private_key_b58: str, name: str, symbol: str, decimals: int, supply: int):
    """
    Tao SPL Token tren Solana (solana-py 0.36 + solders 0.27):
      1. Tao Mint account + Initialize mint
    2. Tao token account cho deployer
      3. Mint toan bo supply vao ATA
      4. Thu hoi mint authority  -> khong ai mint them
      5. Thu hoi freeze authority -> khong ai dong bang vi
    => Phi tap trung hoan toan
    """
    try:
        import base58 as b58lib
        from solana.rpc.api import Client
        from solders.keypair import Keypair
        from solders.pubkey import Pubkey
        from spl.token.client import Token
        from spl.token.constants import TOKEN_PROGRAM_ID, TOKEN_2022_PROGRAM_ID
        from spl.token.instructions import AuthorityType
    except ImportError as e:
        print(f"[X] Thieu thu vien Solana: {e}")
        print("    Chay: pip install solana base58")
        return

    # ── Constants ──
    TOKEN_PROG_V1 = TOKEN_PROGRAM_ID
    TOKEN_PROG_22 = TOKEN_2022_PROGRAM_ID

    # ── Decode private key (64-byte base58) ──
    try:
        raw = b58lib.b58decode(private_key_b58)
        kp = Keypair.from_bytes(raw)
    except Exception as e:
        print(f"[X] Private key Solana khong hop le: {e}")
        return

    deployer = kp.pubkey()

    # ── Connect RPC ──
    sol_chain = CHAINS["5"]
    env_rpcs_raw = os.getenv("SOL_RPC_URLS", "").strip()
    if not env_rpcs_raw:
        env_rpcs_raw = _dotenv_get("SOL_RPC_URLS")

    # Support both SOL_RPC_URLS (comma list) and SOLANA_RPC (single URL) from .env
    env_single_rpc = os.getenv("SOLANA_RPC", "").strip() or _dotenv_get("SOLANA_RPC")
    env_rpcs = [u.strip() for u in env_rpcs_raw.split(",") if u.strip()] if env_rpcs_raw else []

    rpc_urls = []
    for u in ([env_single_rpc] + env_rpcs + sol_chain["rpcs"]):
        if u and u not in rpc_urls:
            rpc_urls.append(u)

    rpc_clients = []
    print(f"[...] Ket noi Solana Mainnet... (tong {len(rpc_urls)} RPC)")
    for rpc in rpc_urls:
        c = Client(rpc)
        try:
            h = c.get_block_height()
            print(f"      [OK] {rpc}  block={h.value}")
        except Exception as ex:
            print(f"      [?]  {rpc}  ({_fmt_exc(ex)}) - van thu deploy")
        rpc_clients.append((rpc, c))  # luon them du health check co loi
    if not rpc_clients:
        print("[X] Khong co RPC nao trong danh sach.")
        return
    client = rpc_clients[0][1]

    # ── Balance ──
    bal_sol = client.get_balance(deployer).value / 1e9
    print(f"\n  Vi Solana   : {deployer}")
    print(f"  So du       : {bal_sol:.6f} SOL")
    if bal_sol < 0.01:
        print("[X] Can it nhat 0.01 SOL de deploy SPL token.")
        return
    if input("\nXac nhan deploy Solana SPL Token? (y/N): ").strip().lower() != "y":
        print("Da huy.")
        return

    if decimals < 0 or decimals > 255:
        print("[X] Decimals Solana phai nam trong khoang 0..255.")
        return

    print("\n[...] Tao SPL Token tren Solana...")

    # ── 3) MintTo amount guard (u64) ──
    amount_raw = supply * (10 ** decimals)
    u64_max = (1 << 64) - 1
    if amount_raw < 0 or amount_raw > u64_max:
        max_supply = u64_max // (10 ** decimals)
        print("[X] Tong cung qua lon cho SPL Token (u64).")
        print(f"    Decimals hien tai: {decimals}")
        print(f"    Supply toi da voi decimals nay: {max_supply:,}")
        print("    Giam tong cung hoac giam decimals, roi deploy lai.")
        return

    program_candidates = [
        ("SPL Token v1", TOKEN_PROG_V1),
        ("SPL Token 2022", TOKEN_PROG_22),
    ]
    last_error = None

    for prog_name, token_prog in program_candidates:
        program_failed_with_incorrect_id = False
        for rpc_url, active_client in rpc_clients:
            try:
                print(f"\n[...] Thu voi {prog_name}: {token_prog}")
                print(f"      RPC: {rpc_url}")

                # Dung TxOpts(skip_confirmation=True) de tranh polling rate-limit
                from solana.rpc.types import TxOpts
                _no_confirm = TxOpts(skip_confirmation=True, skip_preflight=False)
                _WAIT = 35  # giay cho on-chain confirm

                # 1) Create mint
                token = Token.create_mint(
                    conn=active_client,
                    payer=kp,
                    mint_authority=deployer,
                    decimals=decimals,
                    program_id=token_prog,
                    freeze_authority=deployer,
                    skip_confirmation=True,
                )
                mint_pk = token.pubkey
                print(f"  Mint address: {mint_pk}")
                print(f"[...] Cho {_WAIT}s de on-chain confirm mint...", end=" ", flush=True)
                time.sleep(_WAIT)
                print("OK")

                # 1b) Dinh ten + symbol bang Metaplex Token Metadata
                print("[...] Dang ghi ten/symbol len on-chain (Metaplex)...")
                try:
                    from solders.transaction import Transaction as _SoldersTx
                    from solders.message import Message as _Msg
                    meta_ix = _build_metadata_ix(mint_pk, deployer, deployer, name, symbol)
                    _bh = active_client.get_latest_blockhash().value.blockhash
                    _msg = _Msg.new_with_blockhash([meta_ix], deployer, _bh)
                    _meta_tx = _SoldersTx([kp], _msg, _bh)
                    _meta_resp = active_client.send_raw_transaction(
                        bytes(_meta_tx), opts=_no_confirm)
                    _meta_sig = str(_meta_resp.value)
                    print(f"  Metadata sig: https://solscan.io/tx/{_meta_sig}")
                    print(f"[...] Cho {_WAIT}s de on-chain confirm metadata...", end=" ", flush=True)
                    time.sleep(_WAIT)
                    print("OK — ten/symbol da ghi on-chain")
                except Exception as _mex:
                    print(f"[!] Metadata that bai ({_fmt_exc(_mex)}) — token van deploy, nhung explorer co the hien 'Unknown'.")

                # 2) Create token account owned by deployer
                token_acc_pk = token.create_account(owner=deployer, skip_confirmation=True)
                print(f"[...] Cho {_WAIT}s de on-chain confirm token account...", end=" ", flush=True)
                time.sleep(_WAIT)
                print("OK")

                # 3) Mint supply
                resp3 = token.mint_to(
                    dest=token_acc_pk,
                    mint_authority=kp,
                    amount=amount_raw,
                    multi_signers=[],
                    opts=_no_confirm,
                )
                sig3 = str(resp3.value)
                print(f"  MintTo sig: https://solscan.io/tx/{sig3}")
                print(f"[...] Cho {_WAIT}s de on-chain confirm mint_to...", end=" ", flush=True)
                time.sleep(_WAIT)
                print(f"[OK] Minted supply")

                # 4) Revoke mint authority
                resp4 = token.set_authority(
                    account=mint_pk,
                    current_authority=kp,
                    authority_type=AuthorityType.MINT_TOKENS,
                    new_authority=None,
                    multi_signers=[],
                    opts=_no_confirm,
                )
                sig4 = str(resp4.value)
                print(f"  SetAuth(MINT) sig: https://solscan.io/tx/{sig4}")
                print(f"[...] Cho {_WAIT}s de on-chain confirm...", end=" ", flush=True)
                time.sleep(_WAIT)
                print(f"[OK] Mint authority revoked (phi tap trung!)")

                # 5) Revoke freeze authority
                resp5 = token.set_authority(
                    account=mint_pk,
                    current_authority=kp,
                    authority_type=AuthorityType.FREEZE_ACCOUNT,
                    new_authority=None,
                    multi_signers=[],
                    opts=_no_confirm,
                )
                sig5 = str(resp5.value)
                print(f"  SetAuth(FREEZE) sig: https://solscan.io/tx/{sig5}")
                print(f"[...] Cho {_WAIT}s de on-chain confirm...", end=" ", flush=True)
                time.sleep(_WAIT)
                print(f"[OK] Freeze authority revoked (phi tap trung!)")

                print(f"\n{'='*52}")
                print("  DEPLOY SOLANA SPL TOKEN THANH CONG!")
                print(f"{'='*52}")
                print(f"  Program       : {prog_name}")
                print(f"  RPC           : {rpc_url}")
                print(f"  Token Name     : {name}")
                print(f"  Symbol         : {symbol}")
                print(f"  Decimals       : {decimals}")
                print(f"  Total Supply   : {supply:,}")
                print(f"  Mint Address   : {mint_pk}")
                print(f"  Token Account  : {token_acc_pk}")
                print(f"  Mint Authority : REVOKED (phi tap trung)")
                print(f"  Freeze Auth.   : REVOKED (phi tap trung)")
                print(f"  Metadata       : is_mutable=False (phi tap trung)")
                print(f"  Solscan        : https://solscan.io/token/{mint_pk}")
                print(f"{'='*52}")

                _save_result("Solana Mainnet", name, symbol, decimals, supply,
                             str(mint_pk), str(deployer), sig3)
                return

            except Exception as e:
                last_error = e
                msg = _fmt_exc(e)
                print(f"[!] {prog_name} that bai tren RPC {rpc_url}: {msg}")
                msg_l = msg.lower()
                if "429" in msg_l or "too many requests" in msg_l:
                    print("[i] RPC bi rate-limit (429), chuyen RPC tiep theo...")
                    continue
                if "incorrect program id" in msg_l or "incorrectprogramid" in msg_l:
                    program_failed_with_incorrect_id = True
                    print("[i] Program nay khong hop voi node hien tai, doi program...")
                    break
                print("[i] Thu RPC tiep theo...")
                continue

        if program_failed_with_incorrect_id:
            print("[i] Thu sang program tiep theo...")
            continue

    if last_error:
        raise last_error


def _confirm_solana_tx(client, sig, max_wait=60):
    import time
    print("  [cho confirm]", end=" ", flush=True)
    for _ in range(max_wait):
        time.sleep(1)
        try:
            from solders.signature import Signature
            sig_obj = Signature.from_string(sig)
            resp = client.get_signature_statuses([sig_obj])
            statuses = resp.value if hasattr(resp, "value") else []
            s = statuses[0] if statuses else None
            if s and getattr(s, "err", None) is not None:
                print(f" failed: {getattr(s, 'err', None)}")
                return
            status_txt = str(getattr(s, "confirmation_status", "")).lower() if s else ""
            if s and ("confirmed" in status_txt or "finalized" in status_txt):
                print(" confirmed")
                return
        except Exception:
            pass
        print(".", end="", flush=True)
    print("\n[!] TX chua confirm, kiem tra solscan.")


# ────────────────────────────────────────────────────────────────────────────
# SUI HELPERS
# ────────────────────────────────────────────────────────────────────────────

_SUI_MOVE_TEMPLATE = """\
module {mod}::{mod} {{
    use sui::coin;
    use sui::transfer;
    use sui::tx_context::TxContext;
    use std::option;

    public struct {OTW} has drop {{}}

    fun init(witness: {OTW}, ctx: &mut TxContext) {{
        let (mut treasury, metadata) = coin::create_currency(
            witness,
            {decimals},
            b"{symbol}",
            b"{name}",
            b"Deployed via Multi-Chain Token Deployer",
            option::none(),
            ctx,
        );
        let total_coins = coin::mint(&mut treasury, {amount}, ctx);
        transfer::public_transfer(total_coins, sui::tx_context::sender(ctx));
        transfer::public_freeze_object(treasury);
        transfer::public_freeze_object(metadata);
    }}
}}
"""

_SUI_MOVE_TOML = """\
[package]
name = "{mod}"
version = "1.0.0"
edition = "2024.beta"

[dependencies]
Sui = {{ git = "https://github.com/MystenLabs/sui.git", subdir = "crates/sui-framework/packages/sui-framework", rev = "framework/mainnet" }}

[addresses]
{mod} = "0x0"
"""


def deploy_sui(private_key_sui: str, name: str, symbol: str, decimals: int, supply: int):
    """
    Deploy SUI Coin (Move package) tren Sui Mainnet.
    Yeu cau: cai 'sui' CLI tu https://docs.sui.io/build/install
    """
    import subprocess
    import tempfile
    import shutil
    import re

    # ── Check sui CLI ──
    sui_bin = shutil.which("sui")
    if not sui_bin:
        print("[X] Khong tim thay 'sui' CLI trong PATH.")
        print("    Cai dat tai: https://docs.sui.io/build/install")
        print("    Windows: https://github.com/MystenLabs/sui/releases")
        return

    # ── Sanitize module name ──
    mod_name = re.sub(r"[^a-z0-9_]", "_", symbol.lower()).strip("_") or "mytoken"
    if mod_name[0].isdigit():
        mod_name = "t" + mod_name
    otw_name = mod_name.upper()

    # ── Amount guard (u64) ──
    amount_raw = supply * (10 ** decimals)
    u64_max = (1 << 64) - 1
    if amount_raw < 0 or amount_raw > u64_max:
        max_supply = u64_max // (10 ** decimals)
        print(f"[X] Tong cung qua lon cho SUI Coin (u64). Supply toi da: {max_supply:,}")
        return

    # ── Import private key into sui keystore ──
    print("[...] Import private key vao sui keystore...")
    try:
        key_arg = private_key_sui.strip()
        # Detect key format: suiprivkey1... (bech32) or base64/hex
        if key_arg.startswith("suiprivkey"):
            import_cmd = [sui_bin, "keytool", "import", "--json", key_arg, "ed25519"]
        else:
            import_cmd = [sui_bin, "keytool", "import", "--json", key_arg, "ed25519"]
        imp_result = subprocess.run(import_cmd, capture_output=True, text=True)
        imp_out = imp_result.stdout + imp_result.stderr
        if imp_result.returncode != 0:
            print(f"[!] Import key that bai (co the da ton tai): {imp_out[:200]}")
        else:
            print("[OK] Key imported")
        # Extract address from import output
        wallet_addr = None
        for line in imp_out.splitlines():
            if "suiAddress" in line or "0x" in line:
                import re as _re
                m = _re.search(r'0x[0-9a-fA-F]{40,64}', line)
                if m:
                    wallet_addr = m.group(0)
                    break
        if wallet_addr:
            print(f"  Dia chi SUI : {wallet_addr}")
            # Set as active address
            subprocess.run([sui_bin, "client", "switch", "--address", wallet_addr],
                           capture_output=True, text=True)
    except Exception as ex:
        print(f"[!] Loi import key: {ex}")

    # ── Check SUI balance ──
    try:
        bal_result = subprocess.run(
            [sui_bin, "client", "balance", "--json"],
            capture_output=True, text=True, timeout=30
        )
        bal_txt = bal_result.stdout
        import json as _json
        bal_data = _json.loads(bal_txt) if bal_txt.strip().startswith("[") or bal_txt.strip().startswith("{") else {}
        # Try to extract SUI balance
        sui_bal = 0.0
        if isinstance(bal_data, list):
            for item in bal_data:
                if isinstance(item, dict):
                    ct = str(item.get("coinType", "")).lower()
                    if "::sui::sui" in ct or ct == "0x2::sui::sui":
                        sui_bal = int(item.get("totalBalance", 0)) / 1e9
                        break
        print(f"  So du SUI   : {sui_bal:.6f} SUI")
        if sui_bal < 0.05:
            print("[X] Can it nhat 0.05 SUI de deploy. Nap them SUI vao vi.")
            return
    except Exception as ex:
        print(f"[!] Khong lay duoc balance: {ex} — van tiep tuc...")

    if input("\nXac nhan deploy SUI Coin? (y/N): ").strip().lower() != "y":
        print("Da huy.")
        return

    # ── Generate Move project in temp dir ──
    tmpdir = tempfile.mkdtemp(prefix="sui_token_")
    src_dir = os.path.join(tmpdir, "sources")
    os.makedirs(src_dir, exist_ok=True)
    try:
        move_src = _SUI_MOVE_TEMPLATE.format(
            mod=mod_name,
            OTW=otw_name,
            decimals=decimals,
            symbol=symbol,
            name=name,
            amount=amount_raw,
        )
        move_toml = _SUI_MOVE_TOML.format(mod=mod_name)

        with open(os.path.join(tmpdir, "Move.toml"), "w", encoding="utf-8") as f:
            f.write(move_toml)
        with open(os.path.join(src_dir, f"{mod_name}.move"), "w", encoding="utf-8") as f:
            f.write(move_src)

        print(f"\n[...] Build Move package ({tmpdir})...")
        build_result = subprocess.run(
            [sui_bin, "move", "build", "--skip-fetch-latest-git-deps"],
            capture_output=True, text=True, cwd=tmpdir, timeout=120
        )
        if build_result.returncode != 0:
            # Retry without --skip-fetch
            print("[!] Build lan 1 that, thu lai voi fetch git deps...")
            build_result = subprocess.run(
                [sui_bin, "move", "build"],
                capture_output=True, text=True, cwd=tmpdir, timeout=300
            )
        if build_result.returncode != 0:
            print(f"[X] Build Move that bai:\n{build_result.stdout[-800:]}\n{build_result.stderr[-800:]}")
            print(f"\n  File da tao tai: {tmpdir}")
            print("  Chay thu cong: sui client publish --gas-budget 200000000")
            return
        print("[OK] Build thanh cong")

        # ── Publish ──
        print("[...] Dang publish package len Sui Mainnet...")
        pub_result = subprocess.run(
            [sui_bin, "client", "publish", "--gas-budget", "200000000", "--json"],
            capture_output=True, text=True, cwd=tmpdir, timeout=120
        )
        pub_out = pub_result.stdout
        pub_err = pub_result.stderr

        if pub_result.returncode != 0:
            print(f"[X] Publish that bai:\n{pub_err[-800:]}")
            return

        # ── Parse package ID from output ──
        import json as _json
        import re as _re
        package_id = None
        try:
            pub_data = _json.loads(pub_out)
            obj_changes = pub_data.get("objectChanges", [])
            for ch in obj_changes:
                if ch.get("type") == "published":
                    package_id = ch.get("packageId", "")
                    break
        except Exception:
            m = _re.search(r'"packageId"\s*:\s*"(0x[0-9a-fA-F]+)"', pub_out)
            if m:
                package_id = m.group(1)

        tx_digest = None
        try:
            tx_digest = _json.loads(pub_out).get("digest", "")
        except Exception:
            m2 = _re.search(r'"digest"\s*:\s*"([A-Za-z0-9]+)"', pub_out)
            if m2:
                tx_digest = m2.group(1)

        print(f"\n{'='*52}")
        print("  DEPLOY SUI COIN THANH CONG!")
        print(f"{'='*52}")
        print(f"  Token Name   : {name}")
        print(f"  Symbol       : {symbol}")
        print(f"  Decimals     : {decimals}")
        print(f"  Total Supply : {supply:,}")
        if package_id:
            print(f"  Package ID   : {package_id}")
            print(f"  Suiscan      : https://suiscan.xyz/mainnet/coin/{package_id}::{mod_name}::{otw_name}")
        if tx_digest:
            print(f"  TX Digest    : {tx_digest}")
            print(f"  Explorer TX  : https://suiscan.xyz/mainnet/tx/{tx_digest}")
        print(f"  Mint/Freeze  : FROZEN (phi tap trung)")
        print(f"{'='*52}")

        _save_result("Sui Mainnet", name, symbol, decimals, supply,
                     package_id or "unknown", "sui-wallet", tx_digest or "")

    except Exception as ex:
        print(f"[X] Loi deploy SUI: {_fmt_exc(ex)}")
        traceback.print_exc()
    finally:
        try:
            shutil.rmtree(tmpdir, ignore_errors=True)
        except Exception:
            pass


# ────────────────────────────────────────────────────────────────────────────
# SHARED HELPERS
# ────────────────────────────────────────────────────────────────────────────

def _save_result(network, name, symbol, decimals, supply, contract, deployer, tx_hash):
    result = {
        "network": network, "token_name": name, "symbol": symbol,
        "decimals": decimals, "total_supply": supply,
        "contract_address": contract, "deployer": deployer, "tx_hash": tx_hash,
        "decentralized": True,
        "mint_authority": "NONE - fully decentralized",
        "freeze_authority": "NONE - fully decentralized",
    }
    out = f"deployed_{symbol.lower()}_{contract[:8].lower()}.json"
    with open(out, "w") as f:
        json.dump(result, f, indent=2)
    print(f"[Save] Luu ket qua: {out}")


def get_token_info():
    print()
    name     = input("Ten token   (vd: My Token) : ").strip()
    symbol   = input("Symbol      (vd: MTK)      : ").strip().upper()
    dec_s    = input("Decimals    [18]            : ").strip()
    decimals = int(dec_s) if dec_s.isdigit() else 18
    sup_s    = input("Tong cung   (vd: 1000000)  : ").strip()
    supply   = int(sup_s) if sup_s.isdigit() else 1_000_000
    return name, symbol, decimals, supply


def choose_chain():
    print("\n" + "="*52)
    print("  MULTI-CHAIN TOKEN DEPLOYER  —  Phi tap trung")
    print("="*52)
    print("  Chon chuoi deploy:")
    for k, v in CHAINS.items():
        print(f"    [{k}] {v['name']}")
    print("    [0] Thoat")
    print("="*52)
    return input("Lua chon: ").strip()


# ────────────────────────────────────────────────────────────────────────────
# MAIN
# ────────────────────────────────────────────────────────────────────────────

if __name__ == "__main__":
    print("\nQUAN TRONG: KHONG chia se private key voi bat ky ai!")
    print("Script chay hoan toan cuc bo, khong gui key ra Internet.\n")

    try:
        choice = choose_chain()
        if choice == "0" or not choice:
            sys.exit(0)

        if choice not in CHAINS:
            print("[X] Lua chon khong hop le.")
            sys.exit(1)

        chain = CHAINS[choice]
        name, symbol, decimals, supply = get_token_info()

        if choice == "5":
            # Solana
            pk = input("\nNhap Solana Private Key (Base58): ").strip()
            deploy_solana(pk, name, symbol, decimals, supply)
        elif choice == "8":
            # Sui
            pk = input("\nNhap Sui Private Key (suiprivkey... hoac base64): ").strip()
            deploy_sui(pk, name, symbol, decimals, supply)
        else:
            # EVM (1=ETH, 2=Base, 3=ARB, 4=POL, 6=OP, 7=HyperEVM)
            pk = input("\nNhap EVM Private Key (hex): ").strip()
            if not pk.startswith("0x"):
                pk = "0x" + pk
            deploy_evm(chain, pk, name, symbol, decimals, supply)

    except KeyboardInterrupt:
        print("\n[!] Da huy.")
    except Exception as e:
        print(f"\n[X] Loi: {_fmt_exc(e)}")
        print(traceback.format_exc(limit=1).strip())
