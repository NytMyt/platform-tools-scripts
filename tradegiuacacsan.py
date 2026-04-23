import asyncio
import os
import time
import requests
from dotenv import load_dotenv
import ccxt.async_support as ccxt

load_dotenv()

# ====================== CẤU HÌNH ======================
TEST_MODE = False                    # False = chỉ gửi khi có cơ hội thật
WAIT_TIME = 4                        # Giây giữa mỗi lần quét
MIN_NET_PROFIT = 0.25                # USDT tối thiểu để coi là cơ hội
MIN_DIFF_PCT_TO_REPORT = 0.15        # Báo cáo những cặp chênh từ X% trở lên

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
    "BTC/USDT": 0.0005, "ETH/USDT": 0.005, "SOL/USDT": 0.05, "DOGE/USDT": 50,
    "XRP/USDT": 30, "BNB/USDT": 0.05, "ADA/USDT": 30, "AVAX/USDT": 0.5,
    "TRX/USDT": 300, "TON/USDT": 3, "SHIB/USDT": 50000, "LINK/USDT": 0.5,
    "DOT/USDT": 2, "NEAR/USDT": 1, "LTC/USDT": 0.1, "UNI/USDT": 1,
    "APT/USDT": 0.5, "SUI/USDT": 2, "PEPE/USDT": 100000, "HBAR/USDT": 100,
    "ARB/USDT": 5, "FIL/USDT": 1, "ATOM/USDT": 1, "VET/USDT": 100,
    "XLM/USDT": 30, "ETC/USDT": 0.5, "POL/USDT": 10, "OP/USDT": 2,
    "INJ/USDT": 0.5, "FET/USDT": 3,
}

exchanges = {
    'binance': ccxt.binance({
        'apiKey': os.getenv('BINANCE_API_KEY'),
        'secret': os.getenv('BINANCE_API_SECRET'),
        'enableRateLimit': True
    }),
    'bybit': ccxt.bybit({
        'apiKey': os.getenv('BYBIT_API_KEY'),
        'secret': os.getenv('BYBIT_API_SECRET'),
        'options': {'defaultType': 'spot'},
        'enableRateLimit': True
    }),
    'bitget': ccxt.bitget({
        'apiKey': os.getenv('BITGET_API_KEY'),
        'secret': os.getenv('BITGET_API_SECRET'),
        'password': os.getenv('BITGET_PASSPHRASE'),
        'enableRateLimit': True
    })
}

def send_telegram(message):
    try:
        url = f"https://api.telegram.org/bot{TELEGRAM_TOKEN}/sendMessage"
        payload = {
            'chat_id': TELEGRAM_CHAT_ID,
            'text': message,
            'parse_mode': 'HTML'
        }
        requests.post(url, data=payload, timeout=10)
    except Exception as e:
        print(f"❌ Lỗi gửi Telegram: {e}")


# Lấy phí taker chính xác của từng sàn
def get_taker_fee(exchange, symbol):
    try:
        taker = exchange.fees.get('trading', {}).get('taker')
        if taker is not None:
            return float(taker)
        
        market = exchange.markets.get(symbol)
        if market and 'taker' in market:
            return float(market.get('taker', 0.001))
    except:
        pass
    return 0.0010  # Mặc định 0.10%


async def main():
    print("🔄 Đang tải markets từ các sàn...")
    for ex in exchanges.values():
        await ex.load_markets()

    print("✅ Bot Arbitrage 30 coin (có báo cáo định kỳ) đang chạy...")
    send_telegram(
        "🚀 <b>Bot Arbitrage 30 coin đã khởi động!</b>\n"
        "Đang quét thị trường với báo cáo mỗi 4 giây..."
    )

    loop_count = 0

    while True:
        loop_count += 1
        opportunities = []

        print(f"\n🔄 Lần check #{loop_count} - {time.strftime('%H:%M:%S')}")

        for symbol in symbols:
            prices = {}
            for name, ex in exchanges.items():
                try:
                    ticker = await ex.fetch_ticker(symbol)
                    prices[name] = ticker['last']
                except:
                    continue

            if len(prices) < 2:
                continue

            min_ex = min(prices, key=prices.get)
            max_ex = max(prices, key=prices.get)
            min_price = prices[min_ex]
            max_price = prices[max_ex]

            diff_pct = (max_price - min_price) / min_price * 100
            size = order_sizes.get(symbol, 0)

            # Tính phí và lợi nhuận
            fee_buy = get_taker_fee(exchanges[min_ex], symbol)
            fee_sell = get_taker_fee(exchanges[max_ex], symbol)

            gross_profit = (max_price - min_price) * size
            fee_cost_buy = min_price * size * fee_buy
            fee_cost_sell = max_price * size * fee_sell
            net_profit = gross_profit - fee_cost_buy - fee_cost_sell

            print(f"   {symbol:12} | Chênh: {diff_pct:6.3f}% | Net: {net_profit:8.4f} USDT")

            # Lưu cơ hội để báo cáo
            if diff_pct >= MIN_DIFF_PCT_TO_REPORT:
                opportunities.append({
                    'symbol': symbol,
                    'diff_pct': diff_pct,
                    'net_profit': net_profit,
                    'min_ex': min_ex,
                    'max_ex': max_ex,
                    'min_price': min_price,
                    'max_price': max_price,
                    'fee_buy': fee_buy,
                    'fee_sell': fee_sell
                })

            # Gửi thông báo khi có cơ hội thật
            if net_profit > MIN_NET_PROFIT and not TEST_MODE:
                msg = f"""
✅ <b>🚀 CƠ HỘI ARBITRAGE</b>

<b>{symbol}</b>
Chênh lệch: <b>{diff_pct:.3f}%</b>
Lợi nhuận ròng: <b>{net_profit:.4f} USDT</b>

Mua <b>{min_ex.upper()}</b> @{min_price:,.4f}
→ Bán <b>{max_ex.upper()}</b> @{max_price:,.4f}

Phí mua: {fee_buy*100:.3f}% | Phí bán: {fee_sell*100:.3f}%
                """.strip()

                send_telegram(msg)
                print(f"   🎯 === NÊN TRADE {symbol} ===")

        # ================== BÁO CÁO TÓM TẮT ==================
        if opportunities:
            opportunities.sort(key=lambda x: x['net_profit'], reverse=True)
            report = f"""
📊 <b>Báo cáo #{loop_count}</b> — {time.strftime('%H:%M:%S')}

<b>Top {min(5, len(opportunities))} cơ hội tốt nhất:</b>
"""

            for i, op in enumerate(opportunities[:5], 1):
                report += f"""
{i}. <b>{op['symbol']}</b> — {op['diff_pct']:.3f}% — <b>{op['net_profit']:.4f} USDT</b>
   Mua {op['min_ex'].upper()} → Bán {op['max_ex'].upper()}
"""
            send_telegram(report.strip())
        else:
            send_telegram(
                f"📊 <b>Báo cáo #{loop_count}</b> — {time.strftime('%H:%M:%S')}\n"
                f"Không có cặp nào chênh ≥ {MIN_DIFF_PCT_TO_REPORT}%"
            )

        await asyncio.sleep(WAIT_TIME)


if __name__ == "__main__":
    asyncio.run(main())