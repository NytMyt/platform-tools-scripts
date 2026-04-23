import os
import re
import time
import requests
from dataclasses import dataclass
from decimal import Decimal, DecimalException, InvalidOperation
from typing import Optional
from dotenv import load_dotenv

load_dotenv()


# ====================== CẤU HÌNH ======================
CHECK_INTERVAL_SECONDS = int(os.getenv("CHECK_INTERVAL_SECONDS", "45"))
ALERT_COOLDOWN_SECONDS = int(os.getenv("ALERT_COOLDOWN_SECONDS", "180"))
PRICE_SOURCE = os.getenv("PRICE_SOURCE", "binance")


def parse_csv_env(name: str, default_csv: str) -> list[str]:
    value = os.getenv(name, default_csv)
    return [x.strip() for x in value.split(",") if x.strip()]


ETH_RPC_URLS = parse_csv_env(
    "ETH_RPC_URLS",
    f"{os.getenv('ETH_RPC_URL', 'https://ethereum.publicnode.com')},https://eth.llamarpc.com",
)
SOL_RPC_URLS = parse_csv_env("SOL_RPC_URLS", "https://api.mainnet-beta.solana.com")
SOL_FETCH_LATEST_TX = os.getenv("SOL_FETCH_LATEST_TX", "false").strip().lower() == "true"
RPC_CALL_DELAY_SECONDS = float(os.getenv("RPC_CALL_DELAY_SECONDS", "0.25"))
RPC_ENDPOINT_COOLDOWN_SECONDS = int(os.getenv("RPC_ENDPOINT_COOLDOWN_SECONDS", "120"))

WHALE_MOVE_USD_THRESHOLD = float(os.getenv("WHALE_MOVE_USD_THRESHOLD", "100000"))
BALANCE_CHANGE_PCT_THRESHOLD = float(os.getenv("BALANCE_CHANGE_PCT_THRESHOLD", "3.0"))
TX_BURST_THRESHOLD = int(os.getenv("TX_BURST_THRESHOLD", "3"))
REPORT_EVERY_N_LOOPS = int(os.getenv("REPORT_EVERY_N_LOOPS", "20"))
TOKEN_ALERT_MIN_USDT = float(os.getenv("TOKEN_ALERT_MIN_USDT", "5000"))
TOKEN_REPORT_EVERY_N_LOOPS = int(os.getenv("TOKEN_REPORT_EVERY_N_LOOPS", str(REPORT_EVERY_N_LOOPS)))
ACTIVITY_ALERTS_ENABLED = os.getenv("ACTIVITY_ALERTS_ENABLED", "true").strip().lower() == "true"
ACTIVITY_ERROR_COOLDOWN_SECONDS = int(os.getenv("ACTIVITY_ERROR_COOLDOWN_SECONDS", "180"))
TOKEN_HOLDINGS_ALERTS_ENABLED = os.getenv("TOKEN_HOLDINGS_ALERTS_ENABLED", "true").strip().lower() == "true"
TOKEN_HOLDINGS_CHECK_EVERY_N_LOOPS = int(os.getenv("TOKEN_HOLDINGS_CHECK_EVERY_N_LOOPS", "1"))
TOKEN_SEND_INITIAL_HOLDINGS = os.getenv("TOKEN_SEND_INITIAL_HOLDINGS", "true").strip().lower() == "true"

MIN_BTC_WHALE_BALANCE = float(os.getenv("MIN_BTC_WHALE_BALANCE", "100"))
MIN_ETH_WHALE_BALANCE = float(os.getenv("MIN_ETH_WHALE_BALANCE", "1000"))
MIN_SOL_WHALE_BALANCE = float(os.getenv("MIN_SOL_WHALE_BALANCE", "10000"))

BTC_WALLETS = [w.strip() for w in os.getenv("BTC_WHALE_WALLETS", "").split(",") if w.strip()]
ETH_WALLETS = [w.strip() for w in os.getenv("ETH_WHALE_WALLETS", "").split(",") if w.strip()]
SOL_WALLETS = [w.strip() for w in os.getenv("SOL_WHALE_WALLETS", "").split(",") if w.strip()]

TELEGRAM_TOKEN = os.getenv("TELEGRAM_TOKEN", "")
TELEGRAM_CHAT_ID = os.getenv("TELEGRAM_CHAT_ID", "")


# ====================== STATE ======================
@dataclass
class WalletSnapshot:
    chain: str
    address: str
    balance_native: float
    price_usdt: float
    usd_value: float
    tx_count: Optional[int]
    latest_tx_id: Optional[str]
    ts: float


wallet_state: dict[str, WalletSnapshot] = {}
alert_cooldowns: dict[str, float] = {}
rpc_rotation_index: dict[str, int] = {}
rpc_endpoint_cooldown_until: dict[str, float] = {}
jupiter_token_symbol_map: dict[str, str] = {}
jupiter_token_map_loaded_at = 0.0
last_seen_activity_tx: dict[str, str] = {}
activity_cooldown_until: dict[str, float] = {}
token_holdings_state: dict[str, dict[str, dict]] = {}
http_session = requests.Session()
http_session.headers.update({"Accept": "application/json", "Accept-Encoding": "identity", "User-Agent": "whale-bot/1.0"})

KNOWN_ETH_DEX_ADDRESSES = {
    "0xe592427a0aece92de3edee1f18e0157c05861564": "Uniswap V3 Router",
    "0xef1c6e67703c7bd7107eed8303fbe6ec2554bf6b": "Uniswap Universal Router",
    "0x1111111254eeb25477b68fb85ed929f73a960582": "1inch Router",
    "0x7a250d5630b4cf539739df2c5dacab4c659f2488": "Uniswap V2 Router",
    "0xdef1c0ded9bec7f1a1670819833240f027b25eff": "0x Exchange Proxy",
}

KNOWN_SOL_DEX_PROGRAMS = {
    "JUP6LkbZbjS1jKKwapdHNy74zcZ3tLUZoi5NtY5Zy7": "Jupiter",
    "JUP4Fb2cqiRUcaTHdrPC8h2gNsA2ETXiPDD33WcGuJB": "Jupiter",
    "675kPX9MHTjS2zt1qfr1NYHuzeLXfQM9H24wFSUt1Mp8": "Raydium",
    "CAMMCzo5YL8w4VFF8KVHrK22GGUQSMWGSU4kUN8A6s1": "Raydium CLMM",
    "whirLbMiicVdio4qvUfM5KAg6Ct8VwpYzGff3uctyCc": "Orca Whirlpool",
    "9W959DqEETiGZocYWCQPaJ6sCw6BWQjJwNSF7Zq2xqXW": "Orca",
}


# ====================== HELPERS ======================
def request_json(method: str, url: str, **kwargs):
    last_error = None
    for attempt in range(3):
        try:
            response = http_session.request(method, url, timeout=12, **kwargs)
            if response.status_code in (429, 502, 503, 504):
                raise requests.HTTPError(f"{response.status_code} from {url}", response=response)
            response.raise_for_status()
            text = response.text.lstrip() if response.text else ""
            if not text.startswith("{") and not text.startswith("["):
                raise ValueError(f"Response không phải JSON từ {url}")
            return response.json()
        except Exception as exc:
            last_error = exc
            if attempt < 2:
                time.sleep(0.5 + attempt * 0.4)
    raise last_error


def rpc_call_with_fallback(rpc_urls: list[str], payload: dict, label: str) -> dict:
    if not rpc_urls:
        raise RuntimeError(f"{label} RPC list rỗng")

    now = time.time()
    start_idx = rpc_rotation_index.get(label, 0) % len(rpc_urls)
    ordered = [rpc_urls[(start_idx + i) % len(rpc_urls)] for i in range(len(rpc_urls))]

    available = []
    cooling_down = []
    for rpc in ordered:
        key = f"{label}:{rpc}"
        if rpc_endpoint_cooldown_until.get(key, 0) <= now:
            available.append(rpc)
        else:
            cooling_down.append(rpc)

    candidates = available if available else ordered
    rpc_rotation_index[label] = (start_idx + 1) % len(rpc_urls)

    last_error = None
    for rpc in candidates:
        try:
            result = request_json(
                "POST",
                rpc,
                json=payload,
                headers={"Content-Type": "application/json"},
            )
            key = f"{label}:{rpc}"
            if key in rpc_endpoint_cooldown_until:
                rpc_endpoint_cooldown_until.pop(key, None)
            return result
        except Exception as exc:
            last_error = exc
            key = f"{label}:{rpc}"
            rpc_endpoint_cooldown_until[key] = time.time() + RPC_ENDPOINT_COOLDOWN_SECONDS
            continue

    if cooling_down and not available:
        for rpc in cooling_down:
            try:
                result = request_json(
                    "POST",
                    rpc,
                    json=payload,
                    headers={"Content-Type": "application/json"},
                )
                key = f"{label}:{rpc}"
                rpc_endpoint_cooldown_until.pop(key, None)
                return result
            except Exception as exc:
                last_error = exc
                key = f"{label}:{rpc}"
                rpc_endpoint_cooldown_until[key] = time.time() + RPC_ENDPOINT_COOLDOWN_SECONDS

    raise RuntimeError(f"{label} RPC thất bại trên tất cả endpoint: {last_error}")


def fetch_eth_token_positions(address: str, min_usdt: float) -> list[dict]:
    """Lấy token ERC20 có giá trị > min_usdt bằng Ethplorer free endpoint."""
    url = f"https://api.ethplorer.io/getAddressInfo/{address}?apiKey=freekey"
    data = request_json("GET", url)
    positions = []

    for token in data.get("tokens", []):
        info = token.get("tokenInfo", {})
        decimals = safe_token_decimals(info.get("decimals"), 0)
        raw_balance = token.get("rawBalance")
        if raw_balance is None:
            raw_balance = token.get("balance", 0)
        amount = safe_token_amount(raw_balance, decimals)

        price_data = info.get("price") or {}
        usd_rate = safe_float_from_any(price_data.get("rate"), 0)
        usd_value = amount * usd_rate
        if usd_value < min_usdt:
            continue

        positions.append(
            {
                "symbol": info.get("symbol") or "UNK",
                "contract": info.get("address") or "",
                "amount": amount,
                "usd_value": usd_value,
            }
        )

    positions.sort(key=lambda x: x["usd_value"], reverse=True)
    return positions


def normalize_token_amount(amount: float) -> float:
    return round(float(amount), 8)


def safe_int_from_any(value, default: int = 0) -> int:
    try:
        if value is None or value == "":
            return default
        return int(Decimal(str(value)))
    except (DecimalException, InvalidOperation, ValueError, TypeError, OverflowError):
        return default


def safe_float_from_any(value, default: float = 0.0) -> float:
    try:
        if value is None or value == "":
            return default
        decimal_value = Decimal(str(value))
        if not decimal_value.is_finite():
            return default
        return float(decimal_value)
    except (DecimalException, InvalidOperation, ValueError, TypeError, OverflowError):
        return default


def safe_token_decimals(value, default: int = 0) -> int:
    decimals = safe_int_from_any(value, default)
    if decimals < 0:
        return 0
    if decimals > 36:
        return 36
    return decimals


def safe_token_amount(raw_value, decimals_value) -> float:
    try:
        raw_decimal = Decimal(str(raw_value or 0))
        if not raw_decimal.is_finite():
            return 0.0
        decimals = safe_token_decimals(decimals_value, 0)
        return float(raw_decimal / (Decimal(10) ** decimals))
    except (DecimalException, InvalidOperation, ValueError, TypeError, OverflowError, ZeroDivisionError):
        return 0.0


def fetch_eth_token_holdings(address: str, min_usdt: float) -> list[dict]:
    """Lấy ERC20 balance của ví ETH với giá trị >= min_usdt."""
    url = f"https://api.ethplorer.io/getAddressInfo/{address}?apiKey=freekey"
    data = request_json("GET", url)
    holdings = []

    for token in data.get("tokens", []):
        info = token.get("tokenInfo", {})
        decimals = safe_token_decimals(info.get("decimals"), 0)
        raw_balance = token.get("rawBalance")
        if raw_balance is None:
            raw_balance = token.get("balance", 0)
        amount = safe_token_amount(raw_balance, decimals)
        amount = normalize_token_amount(amount)
        if amount <= 0:
            continue

        price_data = info.get("price") or {}
        usd_rate = safe_float_from_any(price_data.get("rate"), 0)
        usd_value = amount * usd_rate
        if usd_value < min_usdt:
            continue

        holdings.append(
            {
                "symbol": info.get("symbol") or "UNK",
                "contract": (info.get("address") or "").lower(),
                "amount": amount,
                "usd_value": usd_value,
            }
        )

    holdings.sort(key=lambda x: x["usd_value"], reverse=True)
    return holdings


def get_sol_token_symbol_map() -> dict[str, str]:
    """Map mint -> symbol từ Jupiter token list, cache 1 giờ."""
    global jupiter_token_symbol_map, jupiter_token_map_loaded_at

    now = time.time()
    if jupiter_token_symbol_map and (now - jupiter_token_map_loaded_at) < 3600:
        return jupiter_token_symbol_map

    try:
        data = request_json("GET", "https://cache.jup.ag/tokens")
        symbol_map = {}
        for item in data if isinstance(data, list) else []:
            mint = item.get("address")
            symbol = item.get("symbol")
            if mint and symbol:
                symbol_map[mint] = symbol
        if symbol_map:
            jupiter_token_symbol_map = symbol_map
            jupiter_token_map_loaded_at = now
    except Exception:
        pass

    return jupiter_token_symbol_map


def fetch_sol_token_positions(address: str, min_usdt: float) -> list[dict]:
    """Lấy token SPL có giá trị > min_usdt bằng SOL RPC + Coingecko token price."""
    token_accounts_resp = rpc_call_with_fallback(
        SOL_RPC_URLS,
        {
            "jsonrpc": "2.0",
            "id": 1,
            "method": "getTokenAccountsByOwner",
            "params": [address, {"programId": "TokenkegQfeZyiNwAJbNbGKPFXCWuBvf9Ss623VQ5DA"}, {"encoding": "jsonParsed"}],
        },
        "SOL",
    )

    values = token_accounts_resp.get("result", {}).get("value", [])
    mint_amounts: dict[str, float] = {}
    for row in values:
        parsed = (
            row.get("account", {})
            .get("data", {})
            .get("parsed", {})
            .get("info", {})
        )
        mint = parsed.get("mint")
        ui_amount = parsed.get("tokenAmount", {}).get("uiAmount")
        if not mint or ui_amount is None:
            continue
        amount = float(ui_amount)
        if amount <= 0:
            continue
        mint_amounts[mint] = mint_amounts.get(mint, 0.0) + amount

    if not mint_amounts:
        return []

    mints = list(mint_amounts.keys())
    prices: dict[str, float] = {}
    for i in range(0, len(mints), 80):
        chunk = mints[i:i + 80]
        contracts = ",".join(chunk)
        url = (
            "https://api.coingecko.com/api/v3/simple/token_price/solana"
            f"?contract_addresses={contracts}&vs_currencies=usd"
        )
        try:
            chunk_data = request_json("GET", url)
            for mint, value in chunk_data.items():
                usd_price = float((value or {}).get("usd") or 0)
                if usd_price > 0:
                    prices[mint] = usd_price
        except Exception:
            continue

    symbol_map = get_sol_token_symbol_map()
    positions = []
    for mint, amount in mint_amounts.items():
        usd_price = prices.get(mint, 0)
        usd_value = amount * usd_price
        if usd_value < min_usdt:
            continue
        symbol = symbol_map.get(mint) or f"SPL-{mint[:4]}"
        positions.append(
            {
                "symbol": symbol,
                "contract": mint,
                "amount": amount,
                "usd_value": usd_value,
            }
        )

    positions.sort(key=lambda x: x["usd_value"], reverse=True)
    return positions


def fetch_sol_token_holdings(address: str, min_usdt: float) -> list[dict]:
    """Lấy SPL token balance của ví SOL với giá trị >= min_usdt."""
    token_accounts_resp = rpc_call_with_fallback(
        SOL_RPC_URLS,
        {
            "jsonrpc": "2.0",
            "id": 1,
            "method": "getTokenAccountsByOwner",
            "params": [address, {"programId": "TokenkegQfeZyiNwAJbNbGKPFXCWuBvf9Ss623VQ5DA"}, {"encoding": "jsonParsed"}],
        },
        "SOL",
    )

    values = token_accounts_resp.get("result", {}).get("value", [])
    symbol_map = get_sol_token_symbol_map()
    aggregated: dict[str, dict] = {}

    for row in values:
        parsed = row.get("account", {}).get("data", {}).get("parsed", {}).get("info", {})
        mint = parsed.get("mint")
        ui_amount = parsed.get("tokenAmount", {}).get("uiAmount")
        if not mint or ui_amount is None:
            continue
        amount = normalize_token_amount(float(ui_amount))
        if amount <= 0:
            continue

        if mint not in aggregated:
            aggregated[mint] = {
                "symbol": symbol_map.get(mint) or f"SPL-{mint[:4]}",
                "contract": mint,
                "amount": 0.0,
            }
        aggregated[mint]["amount"] = normalize_token_amount(aggregated[mint]["amount"] + amount)

    if not aggregated:
        return []

    mints = list(aggregated.keys())
    prices: dict[str, float] = {}
    for i in range(0, len(mints), 80):
        chunk = mints[i:i + 80]
        contracts = ",".join(chunk)
        url = (
            "https://api.coingecko.com/api/v3/simple/token_price/solana"
            f"?contract_addresses={contracts}&vs_currencies=usd"
        )
        try:
            chunk_data = request_json("GET", url)
            for mint, value in chunk_data.items():
                usd_price = float((value or {}).get("usd") or 0)
                if usd_price > 0:
                    prices[mint] = usd_price
        except Exception:
            continue

    holdings = []
    for mint, item in aggregated.items():
        usd_price = prices.get(mint, 0)
        usd_value = item["amount"] * usd_price
        if usd_value < min_usdt:
            continue
        enriched = dict(item)
        enriched["usd_value"] = usd_value
        holdings.append(enriched)

    holdings.sort(key=lambda x: x["usd_value"], reverse=True)
    return holdings


def fetch_wallet_token_holdings(chain: str, address: str) -> list[dict]:
    if chain == "ETH":
        return fetch_eth_token_holdings(address, TOKEN_ALERT_MIN_USDT)
    if chain == "SOL":
        return fetch_sol_token_holdings(address, TOKEN_ALERT_MIN_USDT)
    return []


def holdings_to_map(holdings: list[dict]) -> dict[str, dict]:
    result = {}
    for item in holdings:
        key = item.get("contract") or item.get("symbol")
        result[key] = {
            "symbol": item.get("symbol") or "UNK",
            "contract": item.get("contract") or "",
            "amount": normalize_token_amount(item.get("amount") or 0),
            "usd_value": float(item.get("usd_value") or 0),
        }
    return result


def chunk_lines(lines: list[str], limit: int = 3500) -> list[str]:
    chunks = []
    current = []
    current_len = 0
    for line in lines:
        extra = len(line) + 1
        if current and current_len + extra > limit:
            chunks.append("\n".join(current))
            current = [line]
            current_len = len(line)
        else:
            current.append(line)
            current_len += extra
    if current:
        chunks.append("\n".join(current))
    return chunks


def send_telegram_multiline(lines: list[str]) -> None:
    for chunk in chunk_lines(lines):
        send_telegram(chunk)


def build_holdings_report_lines(chain: str, address: str, holdings: list[dict]) -> list[str]:
    lines = [
        f"🧾 <b>DANH SÁCH TOKEN {chain}</b>",
        f"Ví: <code>{short_addr(address)}</code>",
    ]
    if not holdings:
        lines.append(f"Không có token nào > {TOKEN_ALERT_MIN_USDT:,.0f} USDT trong ví.")
        return lines

    for idx, item in enumerate(holdings, 1):
        lines.append(f"{idx}. {item['symbol']}: {item['amount']:,.8f} (~{item.get('usd_value', 0):,.2f} USDT)")
    return lines


def build_holdings_change_lines(chain: str, address: str, prev_map: dict[str, dict], curr_map: dict[str, dict]) -> list[str]:
    added = []
    removed = []
    changed = []

    for key, item in curr_map.items():
        if key not in prev_map:
            added.append(item)
            continue
        prev_amount = normalize_token_amount(prev_map[key].get("amount") or 0)
        curr_amount = normalize_token_amount(item.get("amount") or 0)
        if prev_amount != curr_amount:
            changed.append((prev_map[key], item))

    for key, item in prev_map.items():
        if key not in curr_map:
            removed.append(item)

    if not added and not removed and not changed:
        return []

    lines = [
        f"🔔 <b>THAY ĐỔI TOKEN {chain}</b>",
        f"Ví: <code>{short_addr(address)}</code>",
    ]

    for item in added:
        lines.append(f"➕ Thêm token {item['symbol']}: {item['amount']:,.8f} (~{item.get('usd_value', 0):,.2f} USDT)")
    for item in removed:
        lines.append(f"➖ Token {item['symbol']} không còn > {TOKEN_ALERT_MIN_USDT:,.0f} USDT")
    for prev_item, curr_item in changed:
        lines.append(
            f"✏️ {curr_item['symbol']}: {prev_item['amount']:,.8f} → {curr_item['amount']:,.8f} "
            f"(~{curr_item.get('usd_value', 0):,.2f} USDT)"
        )
    return lines


def build_token_report_message(loop_index: int, snapshots: dict[str, WalletSnapshot]) -> str:
    now_text = time.strftime("%H:%M:%S")
    lines = [
        f"🧾 <b>Token Report #{loop_index}</b> — {now_text}",
        f"Ngưỡng token báo cáo: > {TOKEN_ALERT_MIN_USDT:,.0f} USDT",
        "",
    ]

    any_token = False
    for key, snap in snapshots.items():
        if snap.chain not in ("ETH", "SOL"):
            continue

        lines.append(
            f"• <b>{snap.chain}</b> <code>{short_addr(snap.address)}</code> | "
            f"Native: {snap.balance_native:,.4f} {snap.chain} (~{snap.usd_value:,.2f} USDT)"
        )

        try:
            if snap.chain == "ETH":
                positions = fetch_eth_token_positions(snap.address, TOKEN_ALERT_MIN_USDT)
            else:
                positions = fetch_sol_token_positions(snap.address, TOKEN_ALERT_MIN_USDT)
        except Exception as exc:
            lines.append(f"  ↳ ❌ Lỗi lấy token: {exc}")
            lines.append("")
            continue

        if not positions:
            lines.append("  ↳ Không có token > ngưỡng")
            lines.append("")
            continue

        any_token = True
        for pos in positions[:8]:
            lines.append(
                f"  ↳ {pos['symbol']}: {pos['amount']:,.4f} (~{pos['usd_value']:,.2f} USDT)"
            )
        lines.append("")

    if not any_token:
        lines.append("Không có token ETH/SOL nào vượt ngưỡng trong các ví theo dõi.")

    return "\n".join(lines)


def classify_btc_activity(address: str) -> Optional[dict]:
    txs = request_json("GET", f"https://blockstream.info/api/address/{address}/txs")
    if not txs:
        return None

    tx = txs[0]
    txid = tx.get("txid")
    vins = tx.get("vin", [])
    vouts = tx.get("vout", [])

    sent_sats = sum(
        int(vin.get("prevout", {}).get("value", 0))
        for vin in vins
        if vin.get("prevout", {}).get("scriptpubkey_address") == address
    )
    recv_sats = sum(
        int(vout.get("value", 0))
        for vout in vouts
        if vout.get("scriptpubkey_address") == address
    )

    net_btc = (recv_sats - sent_sats) / 100_000_000
    counterparty = None
    if net_btc < 0:
        outs = [v.get("scriptpubkey_address") for v in vouts if v.get("scriptpubkey_address") != address]
        counterparty = outs[0] if outs else None
        action = "gửi"
        amount = abs(net_btc)
    elif net_btc > 0:
        ins = [v.get("prevout", {}).get("scriptpubkey_address") for v in vins if v.get("prevout", {}).get("scriptpubkey_address") != address]
        counterparty = ins[0] if ins else None
        action = "nhận"
        amount = net_btc
    else:
        action = "trade"
        amount = 0.0

    return {
        "tx_id": txid,
        "action": action,
        "asset": "BTC",
        "amount": amount,
        "counterparty": counterparty,
        "url": f"https://mempool.space/tx/{txid}",
        "summary": f"{action.upper()} {amount:,.6f} BTC",
    }


def classify_eth_activity(address: str) -> Optional[dict]:
    data = request_json("GET", f"https://api.ethplorer.io/getAddressHistory/{address}?apiKey=freekey&limit=1")
    operations = data.get("operations", []) if isinstance(data, dict) else []
    if not operations:
        return None

    op = operations[0]
    txid = op.get("transactionHash") or op.get("hash")
    from_addr = (op.get("from") or "").lower()
    to_addr = (op.get("to") or "").lower()
    wallet = address.lower()

    token_info = op.get("tokenInfo") or {}
    token_symbol = token_info.get("symbol") or "ETH"
    decimals = safe_token_decimals(token_info.get("decimals"), 18)
    raw_value = op.get("value") or op.get("rawValue") or 0
    try:
        amount = safe_token_amount(raw_value, decimals)
    except Exception:
        amount = 0.0

    method = (op.get("method") or op.get("methodName") or "").lower()
    if to_addr in KNOWN_ETH_DEX_ADDRESSES or "swap" in method or "trade" in method:
        action = "trade"
        counterparty = KNOWN_ETH_DEX_ADDRESSES.get(to_addr, to_addr)
    elif to_addr == wallet and from_addr != wallet:
        action = "nhận"
        counterparty = from_addr
    else:
        action = "gửi"
        counterparty = to_addr or None

    return {
        "tx_id": txid,
        "action": action,
        "asset": token_symbol,
        "amount": amount,
        "counterparty": counterparty,
        "url": f"https://etherscan.io/tx/{txid}" if txid else None,
        "summary": f"{action.upper()} {amount:,.6f} {token_symbol}",
    }


def classify_sol_activity(address: str) -> Optional[dict]:
    sig_resp = rpc_call_with_fallback(
        SOL_RPC_URLS,
        {"jsonrpc": "2.0", "id": 1, "method": "getSignaturesForAddress", "params": [address, {"limit": 1}]},
        "SOL",
    )
    signatures = sig_resp.get("result", [])
    if not signatures:
        return None

    sig = signatures[0].get("signature")
    if not sig:
        return None

    tx_resp = rpc_call_with_fallback(
        SOL_RPC_URLS,
        {
            "jsonrpc": "2.0",
            "id": 1,
            "method": "getTransaction",
            "params": [sig, {"encoding": "jsonParsed", "maxSupportedTransactionVersion": 0}],
        },
        "SOL",
    )
    result = tx_resp.get("result") or {}
    transaction = result.get("transaction") or {}
    meta = result.get("meta") or {}
    message = transaction.get("message") or {}

    account_keys = message.get("accountKeys") or []
    wallet_index = None
    for idx, key in enumerate(account_keys):
        pubkey = key.get("pubkey") if isinstance(key, dict) else key
        if pubkey == address:
            wallet_index = idx
            break

    action = "gửi"
    amount = 0.0
    counterparty = None

    program_ids = []
    for instr in message.get("instructions", []):
        program_id = instr.get("programId") or instr.get("programIdIndex")
        if isinstance(program_id, str):
            program_ids.append(program_id)
    for program_id in program_ids:
        if program_id in KNOWN_SOL_DEX_PROGRAMS:
            action = "trade"
            counterparty = KNOWN_SOL_DEX_PROGRAMS[program_id]
            break

    if wallet_index is not None:
        pre_balances = meta.get("preBalances") or []
        post_balances = meta.get("postBalances") or []
        if wallet_index < len(pre_balances) and wallet_index < len(post_balances):
            pre_sol = float(pre_balances[wallet_index]) / 1_000_000_000
            post_sol = float(post_balances[wallet_index]) / 1_000_000_000
            delta = post_sol - pre_sol
            amount = abs(delta)
            if action != "trade":
                action = "nhận" if delta > 0 else "gửi"

    return {
        "tx_id": sig,
        "action": action,
        "asset": "SOL",
        "amount": amount,
        "counterparty": counterparty,
        "url": f"https://solscan.io/tx/{sig}",
        "summary": f"{action.upper()} {amount:,.6f} SOL",
    }


def fetch_wallet_activity(chain: str, address: str) -> Optional[dict]:
    if chain == "BTC":
        return classify_btc_activity(address)
    if chain == "ETH":
        return classify_eth_activity(address)
    if chain == "SOL":
        return classify_sol_activity(address)
    return None


def build_activity_message(chain: str, address: str, activity: dict) -> str:
    action_emoji = {"gửi": "📤", "nhận": "📥", "trade": "🔄"}.get(activity.get("action"), "ℹ️")
    counterparty = activity.get("counterparty")
    lines = [
        f"{action_emoji} <b>ĐỘNG THÁI VÍ {chain}</b>",
        f"Ví: <code>{short_addr(address)}</code>",
        f"Hành động: <b>{activity.get('action', 'không rõ').upper()}</b>",
        f"Khối lượng: {activity.get('amount', 0):,.6f} {activity.get('asset', chain)}",
    ]
    if counterparty:
        lines.append(f"Đối ứng/Protocol: <code>{short_addr(str(counterparty))}</code>")
    if activity.get("url"):
        lines.append(f"Tx: {activity['url']}")
    return "\n".join(lines)


def is_rate_limit_error(exc: Exception) -> bool:
    text = str(exc).lower()
    return "429" in text or "too many requests" in text or "rate limit" in text


def is_activity_temporarily_paused(chain: str, address: str) -> bool:
    key = f"{chain}:{address}"
    return activity_cooldown_until.get(key, 0) > time.time()


def pause_activity_checks(chain: str, address: str, seconds: int) -> None:
    key = f"{chain}:{address}"
    activity_cooldown_until[key] = time.time() + seconds


def send_telegram(message: str) -> None:
    if not TELEGRAM_TOKEN or not TELEGRAM_CHAT_ID:
        return
    try:
        url = f"https://api.telegram.org/bot{TELEGRAM_TOKEN}/sendMessage"
        requests.post(
            url,
            data={"chat_id": TELEGRAM_CHAT_ID, "text": message, "parse_mode": "HTML"},
            timeout=10,
        )
    except Exception as exc:
        print(f"❌ Telegram lỗi: {exc}")


def fetch_prices_usdt() -> dict[str, float]:
    if PRICE_SOURCE.lower() != "binance":
        raise ValueError("Hiện chỉ hỗ trợ PRICE_SOURCE=binance")

    symbols = ["BTCUSDT", "ETHUSDT", "SOLUSDT"]
    prices = {}
    for symbol in symbols:
        data = request_json("GET", f"https://api.binance.com/api/v3/ticker/price?symbol={symbol}")
        prices[symbol.replace("USDT", "")] = float(data["price"])
    return prices


def fetch_btc_snapshot(address: str, btc_price: float) -> WalletSnapshot:
    base = "https://blockstream.info/api"
    info = request_json("GET", f"{base}/address/{address}")

    chain_stats = info.get("chain_stats", {})
    mempool_stats = info.get("mempool_stats", {})

    funded = chain_stats.get("funded_txo_sum", 0)
    spent = chain_stats.get("spent_txo_sum", 0)
    balance_btc = (funded - spent) / 100_000_000

    tx_count = int(chain_stats.get("tx_count", 0)) + int(mempool_stats.get("tx_count", 0))

    txs = request_json("GET", f"{base}/address/{address}/txs")
    latest_tx_id = txs[0].get("txid") if txs else None

    return WalletSnapshot(
        chain="BTC",
        address=address,
        balance_native=balance_btc,
        price_usdt=btc_price,
        usd_value=balance_btc * btc_price,
        tx_count=tx_count,
        latest_tx_id=latest_tx_id,
        ts=time.time(),
    )


def fetch_eth_snapshot(address: str, eth_price: float) -> WalletSnapshot:
    bal_resp = rpc_call_with_fallback(
        ETH_RPC_URLS,
        {"jsonrpc": "2.0", "id": 1, "method": "eth_getBalance", "params": [address, "latest"]},
        "ETH",
    )
    if bal_resp.get("error"):
        message = bal_resp["error"].get("message", "ETH RPC error (getBalance)")
        raise ValueError(message)

    balance_hex = bal_resp.get("result", "0x0")
    if not isinstance(balance_hex, str) or not balance_hex.startswith("0x"):
        raise ValueError("ETH RPC trả dữ liệu balance không hợp lệ")
    balance_eth = int(balance_hex, 16) / 1e18
    tx_count = None
    latest_tx_id = None

    return WalletSnapshot(
        chain="ETH",
        address=address,
        balance_native=balance_eth,
        price_usdt=eth_price,
        usd_value=balance_eth * eth_price,
        tx_count=tx_count,
        latest_tx_id=latest_tx_id,
        ts=time.time(),
    )


def fetch_sol_snapshot(address: str, sol_price: float) -> WalletSnapshot:
    balance_resp = rpc_call_with_fallback(
        SOL_RPC_URLS,
        {"jsonrpc": "2.0", "id": 1, "method": "getBalance", "params": [address]},
        "SOL",
    )
    if balance_resp.get("error"):
        message = balance_resp["error"].get("message", "Invalid SOL address")
        raise ValueError(message)
    lamports = balance_resp.get("result", {}).get("value", 0)
    balance_sol = float(lamports) / 1_000_000_000

    latest_tx_id = None
    if SOL_FETCH_LATEST_TX:
        try:
            sig_resp = rpc_call_with_fallback(
                SOL_RPC_URLS,
                {
                    "jsonrpc": "2.0",
                    "id": 1,
                    "method": "getSignaturesForAddress",
                    "params": [address, {"limit": 1}],
                },
                "SOL",
            )
            signatures = sig_resp.get("result", [])
            latest_tx_id = signatures[0].get("signature") if signatures else None
        except Exception:
            latest_tx_id = None

    return WalletSnapshot(
        chain="SOL",
        address=address,
        balance_native=balance_sol,
        price_usdt=sol_price,
        usd_value=balance_sol * sol_price,
        tx_count=None,
        latest_tx_id=latest_tx_id,
        ts=time.time(),
    )


def is_whale(snapshot: WalletSnapshot) -> bool:
    if snapshot.chain == "BTC":
        return snapshot.balance_native >= MIN_BTC_WHALE_BALANCE
    if snapshot.chain == "ETH":
        return snapshot.balance_native >= MIN_ETH_WHALE_BALANCE
    if snapshot.chain == "SOL":
        return snapshot.balance_native >= MIN_SOL_WHALE_BALANCE
    return False


def short_addr(address: str) -> str:
    if len(address) <= 14:
        return address
    return f"{address[:8]}...{address[-6:]}"


def looks_like_placeholder(address: str) -> bool:
    lowered = address.lower()
    bad_tokens = ["xxxx", "replace", "example", "your_", "your-", "...", "sample"]
    return any(token in lowered for token in bad_tokens)


def validate_wallet(chain: str, address: str) -> tuple[bool, str]:
    if not address:
        return False, "Rỗng"
    if looks_like_placeholder(address):
        return False, "Đang là địa chỉ mẫu (placeholder), chưa phải ví thật"

    if chain == "BTC":
        if not address.startswith(("1", "3", "bc1")):
            return False, "BTC address phải bắt đầu bằng 1, 3 hoặc bc1"
        if len(address) < 26 or len(address) > 90:
            return False, "Độ dài BTC address không hợp lệ"
        return True, "OK"

    if chain == "ETH":
        if not re.fullmatch(r"0x[a-fA-F0-9]{40}", address):
            return False, "ETH address phải dạng 0x + 40 ký tự hex"
        return True, "OK"

    if chain == "SOL":
        if not re.fullmatch(r"[1-9A-HJ-NP-Za-km-z]{32,44}", address):
            return False, "SOL address phải là base58, dài 32-44 ký tự"
        return True, "OK"

    return False, "Chain chưa hỗ trợ"


def can_alert(key: str, now: float) -> bool:
    last = alert_cooldowns.get(key, 0)
    return (now - last) >= ALERT_COOLDOWN_SECONDS


def mark_alert(key: str, now: float) -> None:
    alert_cooldowns[key] = now


def build_alert_message(curr: WalletSnapshot, prev: WalletSnapshot, tx_delta: int) -> str:
    bal_delta = curr.balance_native - prev.balance_native
    usd_delta = bal_delta * curr.price_usdt
    pct_delta = (abs(bal_delta) / prev.balance_native * 100) if prev.balance_native > 0 else 0

    direction = "📈 TĂNG" if bal_delta > 0 else "📉 GIẢM"
    tx_link = ""
    if curr.latest_tx_id:
        if curr.chain == "BTC":
            tx_link = f"\nTx mới: https://mempool.space/tx/{curr.latest_tx_id}"
        elif curr.chain == "ETH":
            tx_link = f"\nTx mới: https://etherscan.io/tx/{curr.latest_tx_id}"
        elif curr.chain == "SOL":
            tx_link = f"\nTx mới: https://solscan.io/tx/{curr.latest_tx_id}"

    return (
        f"🚨 <b>BẤT THƯỜNG VÍ CÁ VOI {curr.chain}</b>\n"
        f"Ví: <code>{short_addr(curr.address)}</code>\n"
        f"Biến động: {direction}\n"
        f"Số dư: {prev.balance_native:,.4f} → {curr.balance_native:,.4f} {curr.chain}\n"
        f"Δ: {bal_delta:+,.4f} {curr.chain} ({usd_delta:+,.2f} USDT, {pct_delta:.2f}%)\n"
        f"Giá {curr.chain}: {curr.price_usdt:,.2f} USDT\n"
        f"Giá trị ví hiện tại: {curr.usd_value:,.2f} USDT\n"
        f"Tx mới trong vòng quét: {tx_delta}{tx_link}"
    )


def should_alert(curr: WalletSnapshot, prev: WalletSnapshot, tx_delta: int) -> bool:
    bal_delta = curr.balance_native - prev.balance_native
    usd_delta_abs = abs(bal_delta * curr.price_usdt)
    pct_delta = (abs(bal_delta) / prev.balance_native * 100) if prev.balance_native > 0 else 0

    large_value_move = usd_delta_abs >= WHALE_MOVE_USD_THRESHOLD
    large_balance_pct = pct_delta >= BALANCE_CHANGE_PCT_THRESHOLD and abs(bal_delta) > 0
    tx_burst = tx_delta >= TX_BURST_THRESHOLD

    return large_value_move or large_balance_pct or tx_burst


def fetch_snapshot(chain: str, address: str, prices: dict[str, float]) -> WalletSnapshot:
    if chain == "BTC":
        return fetch_btc_snapshot(address, prices["BTC"])
    if chain == "ETH":
        return fetch_eth_snapshot(address, prices["ETH"])
    if chain == "SOL":
        return fetch_sol_snapshot(address, prices["SOL"])
    raise ValueError(f"Chain chưa hỗ trợ: {chain}")


def monitor_loop() -> None:
    wallets_raw = [("BTC", w) for w in BTC_WALLETS] + [("ETH", w) for w in ETH_WALLETS] + [("SOL", w) for w in SOL_WALLETS]
    wallets = []
    invalid_wallets = []

    for chain, address in wallets_raw:
        ok, reason = validate_wallet(chain, address)
        if ok:
            wallets.append((chain, address))
        else:
            invalid_wallets.append((chain, address, reason))

    if not wallets:
        raise ValueError(
            "Không có ví hợp lệ để theo dõi. Hãy điền BTC_WHALE_WALLETS / ETH_WHALE_WALLETS / SOL_WHALE_WALLETS trong .env"
        )

    if invalid_wallets:
        print("⚠️ Bỏ qua ví không hợp lệ:")
        for chain, address, reason in invalid_wallets:
            print(f"   - {chain} {short_addr(address)}: {reason}")

    print(f"🚀 Whale bot khởi động. Theo dõi {len(wallets)} ví | Chu kỳ {CHECK_INTERVAL_SECONDS}s")
    send_telegram(
        "🚀 <b>Whale Alert Bot đã khởi động</b>\n"
        f"Theo dõi {len(wallets)} ví BTC/ETH/SOL\n"
        f"Ngưỡng cảnh báo: {WHALE_MOVE_USD_THRESHOLD:,.0f} USDT"
    )

    loop_index = 0

    while True:
        loop_index += 1
        start = time.time()
        now_text = time.strftime("%H:%M:%S")
        print(f"\n🔄 Vòng quét #{loop_index} - {now_text}")

        try:
            prices = fetch_prices_usdt()
            print(f"💵 BTC={prices['BTC']:.2f} | ETH={prices['ETH']:.2f} | SOL={prices['SOL']:.2f}")
        except Exception as exc:
            print(f"❌ Lỗi lấy giá: {exc}")
            time.sleep(CHECK_INTERVAL_SECONDS)
            continue

        whales_found = 0
        alerts_sent = 0
        latest_snapshots: dict[str, WalletSnapshot] = {}

        for chain, address in wallets:
            key = f"{chain}:{address}"
            try:
                curr = fetch_snapshot(chain, address, prices)
            except Exception as exc:
                print(f"   ❌ {chain} {short_addr(address)}: {exc}")
                if chain in ("ETH", "SOL") and RPC_CALL_DELAY_SECONDS > 0:
                    time.sleep(RPC_CALL_DELAY_SECONDS)
                continue

            whale = is_whale(curr)
            if whale:
                whales_found += 1

            if TOKEN_HOLDINGS_ALERTS_ENABLED and chain in ("ETH", "SOL"):
                if loop_index % max(1, TOKEN_HOLDINGS_CHECK_EVERY_N_LOOPS) == 0:
                    try:
                        holdings = fetch_wallet_token_holdings(chain, address)
                        holdings_map = holdings_to_map(holdings)
                        holdings_key = f"holdings:{chain}:{address}"
                        prev_holdings = token_holdings_state.get(holdings_key)

                        if prev_holdings is None:
                            token_holdings_state[holdings_key] = holdings_map
                            if TOKEN_SEND_INITIAL_HOLDINGS:
                                send_telegram_multiline(build_holdings_report_lines(chain, address, holdings))
                        else:
                            change_lines = build_holdings_change_lines(chain, address, prev_holdings, holdings_map)
                            token_holdings_state[holdings_key] = holdings_map
                            if change_lines:
                                send_telegram_multiline(change_lines)
                    except Exception as exc:
                        print(f"   ❌ Token holdings {chain} {short_addr(address)}: {exc}")

            if ACTIVITY_ALERTS_ENABLED:
                if is_activity_temporarily_paused(chain, address):
                    pass
                else:
                    try:
                        activity = fetch_wallet_activity(chain, address)
                        if activity and activity.get("tx_id"):
                            last_key = f"activity:{chain}:{address}"
                            last_tx = last_seen_activity_tx.get(last_key)
                            if last_tx is None:
                                last_seen_activity_tx[last_key] = activity["tx_id"]
                            elif last_tx != activity["tx_id"]:
                                send_telegram(build_activity_message(chain, address, activity))
                                last_seen_activity_tx[last_key] = activity["tx_id"]
                    except Exception as exc:
                        if chain == "SOL" and is_rate_limit_error(exc):
                            pause_activity_checks(chain, address, ACTIVITY_ERROR_COOLDOWN_SECONDS)
                            print(
                                f"   ⏳ Activity {chain} {short_addr(address)} tạm dừng {ACTIVITY_ERROR_COOLDOWN_SECONDS}s do rate limit"
                            )
                        else:
                            print(f"   ❌ Activity {chain} {short_addr(address)}: {exc}")

            prev = wallet_state.get(key)
            wallet_state[key] = curr
            latest_snapshots[key] = curr

            if not prev:
                whale_tag = "🐋" if whale else "-"
                print(f"   {whale_tag} {chain} {short_addr(address)} | {curr.balance_native:,.4f} {chain} | {curr.usd_value:,.0f} USDT")
                continue

            tx_delta = 0
            if prev.tx_count is not None and curr.tx_count is not None:
                tx_delta = max(0, curr.tx_count - prev.tx_count)
            elif curr.latest_tx_id and prev.latest_tx_id and curr.latest_tx_id != prev.latest_tx_id:
                tx_delta = 1

            bal_delta = curr.balance_native - prev.balance_native
            if bal_delta != 0:
                print(
                    f"   {'🐋' if whale else '-'} {chain} {short_addr(address)} | Δ {bal_delta:+,.6f} {chain} | tx +{tx_delta}"
                )

            if not whale:
                continue

            if should_alert(curr, prev, tx_delta) and can_alert(key, curr.ts):
                send_telegram(build_alert_message(curr, prev, tx_delta))
                mark_alert(key, curr.ts)
                alerts_sent += 1

            if chain in ("ETH", "SOL") and RPC_CALL_DELAY_SECONDS > 0:
                time.sleep(RPC_CALL_DELAY_SECONDS)

        if loop_index % REPORT_EVERY_N_LOOPS == 0:
            send_telegram(
                f"📊 <b>Whale Bot Report #{loop_index}</b>\n"
                f"Whale wallets hiện tại: {whales_found}\n"
                f"Alerts vòng này: {alerts_sent}\n"
                f"Giá: BTC {prices['BTC']:.2f} | ETH {prices['ETH']:.2f} | SOL {prices['SOL']:.2f}"
            )

        if loop_index % TOKEN_REPORT_EVERY_N_LOOPS == 0:
            send_telegram(build_token_report_message(loop_index, latest_snapshots))

        elapsed = time.time() - start
        sleep_for = max(2, CHECK_INTERVAL_SECONDS - int(elapsed))
        print(f"⏱ Xong {elapsed:.2f}s | Whale={whales_found} | Alerts={alerts_sent} | ngủ {sleep_for}s")
        time.sleep(sleep_for)


if __name__ == "__main__":
    try:
        monitor_loop()
    except KeyboardInterrupt:
        print("\n⛔ Dừng bot theo yêu cầu.")
