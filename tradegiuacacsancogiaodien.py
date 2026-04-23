import asyncio
import os
import time
import requests
from dotenv import load_dotenv
import ccxt.async_support as ccxt

load_dotenv()

# ====================== CẤU HÌNH ======================
TEST_MODE = False
WAIT_TIME = 4                        # Giây giữa mỗi lần quét
MIN_NET_PROFIT = 0.25                # USDT tối thiểu để coi là cơ hội thật
MIN_DIFF_PCT_TO_REPORT = 0.15        # Báo cáo cặp chênh từ X% trở lên
ALERT_COOLDOWN = 60                  # Giây chờ trước khi re-alert cùng symbol
REPORT_INTERVAL = 5                  # Gửi báo cáo tổng mỗi N vòng quét (tránh spam)

# Phí rút coin ước tính (USDT) — chi phí thực tế lớn nhất của arbitrage
# Cần cập nhật theo từng sàn, đây là ước tính bảo thủ
WITHDRAWAL_FEES = {
    "BTC/USDT":  0.5,   "ETH/USDT":  1.0,   "SOL/USDT":  0.2,
    "DOGE/USDT": 1.0,   "XRP/USDT":  0.5,   "BNB/USDT":  0.3,
    "ADA/USDT":  0.5,   "AVAX/USDT": 0.3,   "TRX/USDT":  0.5,
    "TON/USDT":  0.3,   "SHIB/USDT": 2.0,   "LINK/USDT": 0.5,
    "DOT/USDT":  0.5,   "NEAR/USDT": 0.3,   "LTC/USDT":  0.3,
    "UNI/USDT":  1.0,   "APT/USDT":  0.3,   "SUI/USDT":  0.3,
    "PEPE/USDT": 2.0,   "HBAR/USDT": 0.5,   "ARB/USDT":  0.5,
    "FIL/USDT":  0.5,   "ATOM/USDT": 0.3,   "VET/USDT":  1.0,
    "XLM/USDT":  0.3,   "ETC/USDT":  0.5,   "POL/USDT":  0.5,
    "OP/USDT":   0.5,   "INJ/USDT":  0.3,   "FET/USDT":  0.5,
}

TELEGRAM_TOKEN = os.getenv('TELEGRAM_TOKEN')
TELEGRAM_CHAT_ID = os.getenv('TELEGRAM_CHAT_ID')

# ====================== 30 CẶP COIN ======================
symbols = [
    "BTC/USDT", "ETH/USDT", "SOL/USDT", "DOGE/USDT", "XRP/USDT",
    "BNB/USDT", "ADA/USDT", "AVAX/USDT", "TRX/USDT", "TON/USDT",
    "SHIB/USDT", "LINK/USDT", "DOT/USDT", "NEAR/USDT", "LTC/USDT",
    "UNI/USDT", "APT/USDT", "SUI/USDT", "PEPE/USDT", "HBAR/USDT",
    "ARB/USDT", "FIL/USDT", "ATOM/USDT", "VET/USDT", "XLM/USDT",
    "ETC/USDT", "POL/USDT", "OP/USDT", "INJ/USDT", "FET/USDT"
]

order_sizes = {
    "BTC/USDT": 0.0005, "ETH/USDT": 0.005,  "SOL/USDT": 0.05,   "DOGE/USDT": 50,
    "XRP/USDT": 30,     "BNB/USDT": 0.05,   "ADA/USDT": 30,     "AVAX/USDT": 0.5,
    "TRX/USDT": 300,    "TON/USDT": 3,      "SHIB/USDT": 50000, "LINK/USDT": 0.5,
    "DOT/USDT": 2,      "NEAR/USDT": 1,     "LTC/USDT": 0.1,    "UNI/USDT": 1,
    "APT/USDT": 0.5,    "SUI/USDT": 2,      "PEPE/USDT": 100000,"HBAR/USDT": 100,
    "ARB/USDT": 5,      "FIL/USDT": 1,      "ATOM/USDT": 1,     "VET/USDT": 100,
    "XLM/USDT": 30,     "ETC/USDT": 0.5,    "POL/USDT": 10,     "OP/USDT": 2,
    "INJ/USDT": 0.5,    "FET/USDT": 3,
}

# ====================== SÀN GIAO DỊCH ======================
exchanges = {
    'binance': ccxt.binance({
        'apiKey': os.getenv('BINANCE_API_KEY'),
        'secret': os.getenv('BINANCE_API_SECRET'),
        'enableRateLimit': True,
    }),
    'bybit': ccxt.bybit({
        'apiKey': os.getenv('BYBIT_API_KEY'),
        'secret': os.getenv('BYBIT_API_SECRET'),
        'options': {'defaultType': 'spot'},
        'enableRateLimit': True,
    }),
    'bitget': ccxt.bitget({
        'apiKey': os.getenv('BITGET_API_KEY'),
        'secret': os.getenv('BITGET_API_SECRET'),
        'password': os.getenv('BITGET_PASSPHRASE'),
        'enableRateLimit': True,
    }),
}

# Phí taker mặc định theo sàn (fallback nếu không đọc được từ API)
DEFAULT_TAKER_FEES = {
    'binance': 0.001,   # 0.10%
    'bybit':   0.001,   # 0.10%
    'bitget':  0.002,   # 0.20%
}

# ====================== TRẠNG THÁI ======================
alert_cooldowns: dict[str, float] = {}   # symbol -> timestamp gửi lần cuối


# ====================== HELPERS ======================

def send_telegram(message: str) -> None:
    """Gửi tin nhắn Telegram, bỏ qua lỗi để không làm crash bot."""
    if not TELEGRAM_TOKEN or not TELEGRAM_CHAT_ID:
        return
    try:
        url = f"https://api.telegram.org/bot{TELEGRAM_TOKEN}/sendMessage"
        requests.post(
            url,
            data={'chat_id': TELEGRAM_CHAT_ID, 'text': message, 'parse_mode': 'HTML'},
            timeout=10,
        )
    except Exception as e:
        print(f"❌ Lỗi gửi Telegram: {e}")


def get_taker_fee(exchange_name: str, exchange_obj, symbol: str) -> float:
    """
    Lấy phí taker theo thứ tự ưu tiên:
    1. Từ market data của symbol cụ thể
    2. Từ exchange.fees chung
    3. Fallback cứng theo tên sàn
    """
    try:
        market = exchange_obj.markets.get(symbol, {})
        if market.get('taker') is not None:
            return float(market['taker'])
        trading_fees = exchange_obj.fees.get('trading', {})
        if trading_fees.get('taker') is not None:
            return float(trading_fees['taker'])
    except Exception:
        pass
    return DEFAULT_TAKER_FEES.get(exchange_name, 0.001)


def calc_net_profit(
    symbol: str,
    buy_ex: str, buy_ex_obj,
    sell_ex: str, sell_ex_obj,
    buy_price: float, sell_price: float,
) -> tuple[float, float, float]:
    """
    Tính lợi nhuận ròng có tính:
    - Phí taker mua + bán
    - Phí rút coin ước tính

    Trả về: (gross_profit, fee_total, net_profit) — đơn vị USDT
    """
    size = order_sizes.get(symbol, 0)
    fee_buy  = get_taker_fee(buy_ex,  buy_ex_obj,  symbol)
    fee_sell = get_taker_fee(sell_ex, sell_ex_obj, symbol)

    gross      = (sell_price - buy_price) * size
    cost_buy   = buy_price  * size * fee_buy
    cost_sell  = sell_price * size * fee_sell
    withdrawal = WITHDRAWAL_FEES.get(symbol, 1.0)   # phí rút ước tính
    fee_total  = cost_buy + cost_sell + withdrawal

    return gross, fee_total, gross - fee_total


# ====================== FETCH SONG SONG ======================

async def fetch_ticker_safe(exchange_obj, symbol: str) -> float | None:
    """Fetch ticker với retry 2 lần, trả None nếu thất bại."""
    for attempt in range(2):
        try:
            ticker = await exchange_obj.fetch_ticker(symbol)
            price = ticker.get('last') or ticker.get('bid')
            return float(price) if price else None
        except Exception:
            if attempt == 0:
                await asyncio.sleep(0.3)
    return None


async def fetch_all_prices(symbol: str) -> dict[str, float]:
    """Fetch giá của 1 symbol từ tất cả sàn song song."""
    tasks = {
        name: fetch_ticker_safe(ex, symbol)
        for name, ex in exchanges.items()
    }
    results = await asyncio.gather(*tasks.values(), return_exceptions=True)
    prices = {}
    for name, price in zip(tasks.keys(), results):
        if isinstance(price, float):
            prices[name] = price
    return prices


async def scan_all_symbols() -> list[dict]:
    """
    Quét toàn bộ 30 symbol SONG SONG.
    Trả về list cơ hội đã lọc, sắp xếp theo net_profit giảm dần.
    """
    # Tạo tất cả task cùng lúc
    tasks = [fetch_all_prices(sym) for sym in symbols]
    all_prices = await asyncio.gather(*tasks)

    opportunities = []

    for symbol, prices in zip(symbols, all_prices):
        if len(prices) < 2:
            continue

        buy_ex  = min(prices, key=prices.get)
        sell_ex = max(prices, key=prices.get)

        if buy_ex == sell_ex:
            continue

        buy_price  = prices[buy_ex]
        sell_price = prices[sell_ex]
        diff_pct   = (sell_price - buy_price) / buy_price * 100

        gross, fee_total, net_profit = calc_net_profit(
            symbol,
            buy_ex,  exchanges[buy_ex],
            sell_ex, exchanges[sell_ex],
            buy_price, sell_price,
        )

        row = {
            'symbol':     symbol,
            'diff_pct':   diff_pct,
            'net_profit': net_profit,
            'gross':      gross,
            'fee_total':  fee_total,
            'buy_ex':     buy_ex,
            'sell_ex':    sell_ex,
            'buy_price':  buy_price,
            'sell_price': sell_price,
            'all_prices': prices,
        }

        if diff_pct >= MIN_DIFF_PCT_TO_REPORT or net_profit > MIN_NET_PROFIT:
            opportunities.append(row)

    opportunities.sort(key=lambda x: x['net_profit'], reverse=True)
    return opportunities


# ====================== TELEGRAM MESSAGES ======================

def fmt_opportunity_alert(op: dict) -> str:
    prices_str = " | ".join(
        f"{ex.upper()}={p:,.4f}" for ex, p in op['all_prices'].items()
    )
    return (
        f"🚀 <b>CƠ HỘI ARBITRAGE</b>\n\n"
        f"<b>{op['symbol']}</b> — chênh <b>{op['diff_pct']:.3f}%</b>\n"
        f"Mua <b>{op['buy_ex'].upper()}</b> @{op['buy_price']:,.4f}\n"
        f"Bán <b>{op['sell_ex'].upper()}</b> @{op['sell_price']:,.4f}\n\n"
        f"Gross: {op['gross']:.4f} USDT\n"
        f"Phí (trade+rút): {op['fee_total']:.4f} USDT\n"
        f"<b>Net profit: {op['net_profit']:.4f} USDT</b>\n\n"
        f"Giá các sàn: {prices_str}"
    )


def fmt_summary_report(loop: int, opps: list[dict]) -> str:
    ts = time.strftime('%H:%M:%S')
    if not opps:
        return (
            f"📊 <b>Báo cáo #{loop}</b> — {ts}\n"
            f"Không có cặp nào chênh ≥ {MIN_DIFF_PCT_TO_REPORT}%"
        )

    lines = [f"📊 <b>Báo cáo #{loop}</b> — {ts}\n<b>Top {min(5, len(opps))} cơ hội:</b>"]
    for i, op in enumerate(opps[:5], 1):
        flag = "✅" if op['net_profit'] > MIN_NET_PROFIT else "⚠️"
        lines.append(
            f"{i}. {flag} <b>{op['symbol']}</b> "
            f"{op['diff_pct']:.3f}% → <b>{op['net_profit']:.4f} USDT</b> "
            f"({op['buy_ex'].upper()}→{op['sell_ex'].upper()})"
        )
    return "\n".join(lines)


# ====================== MAIN LOOP ======================

async def main():
    print("🔄 Đang tải markets từ các sàn (song song)...")
    await asyncio.gather(*[ex.load_markets() for ex in exchanges.values()])
    print("✅ Markets loaded. Bot arbitrage 30 coin đang chạy...\n")

    send_telegram(
        "🚀 <b>Bot Arbitrage 30 coin đã khởi động!</b>\n"
        "Quét song song — nhanh hơn ~10× so với tuần tự."
    )

    loop_count = 0

    while True:
        loop_count += 1
        t_start = time.time()
        print(f"🔄 Lần #{loop_count} — {time.strftime('%H:%M:%S')}")

        try:
            opportunities = await scan_all_symbols()
        except Exception as e:
            print(f"❌ Lỗi scan: {e}")
            await asyncio.sleep(WAIT_TIME)
            continue

        now = time.time()

        for op in opportunities:
            sym = op['symbol']
            net = op['net_profit']

            # In console
            marker = "🎯" if net > MIN_NET_PROFIT else "  "
            print(
                f"  {marker} {sym:12} | {op['diff_pct']:6.3f}% | "
                f"net {net:+8.4f} USDT | "
                f"{op['buy_ex'].upper()}→{op['sell_ex'].upper()}"
            )

            # Gửi alert nếu đủ lợi nhuận và qua cooldown
            if net > MIN_NET_PROFIT and not TEST_MODE:
                last_alert = alert_cooldowns.get(sym, 0)
                if now - last_alert >= ALERT_COOLDOWN:
                    send_telegram(fmt_opportunity_alert(op))
                    alert_cooldowns[sym] = now

        # Báo cáo tổng định kỳ (không gửi mỗi vòng)
        if loop_count % REPORT_INTERVAL == 0:
            send_telegram(fmt_summary_report(loop_count, opportunities))

        elapsed = time.time() - t_start
        sleep_for = max(0, WAIT_TIME - elapsed)
        print(f"   ⏱ Hoàn thành trong {elapsed:.2f}s, nghỉ {sleep_for:.1f}s")
        await asyncio.sleep(sleep_for)


async def shutdown():
    """Đóng tất cả kết nối sàn sạch sẽ."""
    await asyncio.gather(*[ex.close() for ex in exchanges.values()])


if __name__ == "__main__":
    try:
        asyncio.run(main())
    except KeyboardInterrupt:
        print("\n⛔ Bot dừng. Đóng kết nối...")
        asyncio.run(shutdown())
        print("✅ Đã đóng tất cả kết nối.")