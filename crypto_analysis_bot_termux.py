import argparse
import os
import sys
import time
from datetime import datetime

import ccxt
import pandas as pd
import requests
from dotenv import load_dotenv

load_dotenv()

buy_prices = {}

CEX_EXCHANGES = {
    'Binance': ccxt.binance({
        'apiKey': os.getenv('BINANCE_API_KEY'),
        'secret': os.getenv('BINANCE_API_SECRET'),
        'enableRateLimit': True,
        'options': {
            'adjustForTimeDifference': True,
        },
    }),
    'Bybit': ccxt.bybit({'enableRateLimit': True, 'options': {'defaultType': 'spot'}}),
    'OKX': ccxt.okx({'enableRateLimit': True, 'options': {'defaultType': 'spot'}}),
}

DEX_SEARCH_URL = 'https://api.dexscreener.com/latest/dex/search?q={}'

TELEGRAM_TOKEN = os.getenv('TELEGRAM_BOT_TOKEN')
TELEGRAM_CHAT_ID = os.getenv('TELEGRAM_CHAT_ID')


def normalize_symbol(symbol: str) -> str:
    symbol = symbol.strip().upper()
    if '/' in symbol:
        return symbol
    if symbol.endswith('USDT') or symbol.endswith('USD'):
        return symbol
    return f'{symbol}/USDT'


def fetch_cex_ticker(symbol: str) -> dict[str, float]:
    prices = {}
    for name, exchange in CEX_EXCHANGES.items():
        try:
            ticker = exchange.fetch_ticker(symbol)
            last = ticker.get('last') or ticker.get('bid') or ticker.get('ask')
            prices[name] = float(last)
        except Exception as exc:
            prices[name] = None
            print(f'⚠️ Không lấy được giá {name}: {exc}')
    return prices


def fetch_binance_ticker(symbol: str) -> dict[str, float] | None:
    try:
        ticker = CEX_EXCHANGES['Binance'].fetch_ticker(symbol)
        return {
            'last': float(ticker.get('last')) if ticker.get('last') is not None else None,
            'bid': float(ticker.get('bid')) if ticker.get('bid') is not None else None,
            'ask': float(ticker.get('ask')) if ticker.get('ask') is not None else None,
        }
    except Exception as exc:
        print(f'⚠️ Không lấy được ticker Binance: {exc}')
        return None


def fetch_cex_ohlcv(symbol: str, timeframe: str = '1h', limit: int = 120) -> pd.DataFrame | None:
    exchange = CEX_EXCHANGES['Binance']
    try:
        ohlcv = exchange.fetch_ohlcv(symbol, timeframe=timeframe, limit=limit)
        df = pd.DataFrame(ohlcv, columns=['timestamp', 'open', 'high', 'low', 'close', 'volume'])
        df['timestamp'] = pd.to_datetime(df['timestamp'], unit='ms')
        return df
    except Exception as exc:
        print(f'❌ Lỗi fetch OHLCV: {exc}')
        return None


def calculate_indicators(df: pd.DataFrame) -> pd.DataFrame:
    df = df.copy()
    df['MA20'] = df['close'].rolling(20).mean()
    df['MA50'] = df['close'].rolling(50).mean()
    delta = df['close'].diff()
    gain = delta.clip(lower=0).rolling(14).mean()
    loss = (-delta.clip(upper=0)).rolling(14).mean()
    rs = gain / loss.replace(0, 1e-9)
    df['RSI'] = 100 - (100 / (1 + rs))
    df['change_1h'] = df['close'].pct_change() * 100
    df['change_24h'] = df['close'].pct_change(periods=24) * 100
    return df


def analyze_chart(df: pd.DataFrame) -> dict:
    last = df.iloc[-1]
    direction = 'Bullish' if last['close'] > last['MA50'] else 'Bearish'
    ma_signal = 'MA20 > MA50' if last['MA20'] > last['MA50'] else 'MA20 < MA50'
    rsi = float(last['RSI']) if pd.notna(last['RSI']) else None
    return {
        'last_close': float(last['close']),
        'ma20': float(last['MA20']) if pd.notna(last['MA20']) else None,
        'ma50': float(last['MA50']) if pd.notna(last['MA50']) else None,
        'rsi': rsi,
        'direction': direction,
        'ma_signal': ma_signal,
        'change_1h': float(last['change_1h']) if pd.notna(last['change_1h']) else None,
        'change_24h': float(last['change_24h']) if pd.notna(last['change_24h']) else None,
    }


def fetch_dex_data(query: str) -> dict | None:
    url = DEX_SEARCH_URL.format(requests.utils.quote(query))
    try:
        response = requests.get(url, timeout=15)
        response.raise_for_status()
        data = response.json()
        pairs = data.get('pairs') or []
        if not pairs:
            return None

        token = query.split('/')[0].upper()
        stable_pairs = [p for p in pairs if p.get('quoteToken', {}).get('symbol') in ('USDT', 'USDC', 'BUSD')]
        pair = stable_pairs[0] if stable_pairs else pairs[0]

        return {
            'chain': pair.get('chainId') or pair.get('chain') or 'unknown',
            'dex': pair.get('dexId') or pair.get('dex') or 'dex',
            'price_usd': float(pair.get('priceUsd', 0) or 0),
            'price_change_1h': float(pair.get('priceChange1h', 0) or 0),
            'price_change_24h': float(pair.get('priceChange24h', 0) or 0),
            'liquidity_usd': float(pair.get('liquidityUsd', 0) or 0),
        }
    except Exception as exc:
        return None


def send_telegram(message: str) -> None:
    if not TELEGRAM_TOKEN or not TELEGRAM_CHAT_ID:
        print(f"[Telegram] {message}")
        return
    try:
        requests.post(
            f'https://api.telegram.org/bot{TELEGRAM_TOKEN}/sendMessage',
            data={
                'chat_id': TELEGRAM_CHAT_ID,
                'text': message,
                'parse_mode': 'HTML',
            },
            timeout=15,
        )
        print(f"✅ Đã gửi Telegram: {message[:50]}...")
    except Exception as exc:
        print(f'❌ Lỗi gửi Telegram: {exc}')


def decide_signal(analysis: dict) -> str:
    if analysis['rsi'] is not None and analysis['rsi'] > 70:
        return 'RSI quá mua (>70)'
    if analysis['ma20'] is None or analysis['ma50'] is None:
        return 'Chưa đủ dữ liệu'
    if analysis['ma20'] > analysis['ma50'] and analysis['direction'] == 'Bullish':
        if analysis['rsi'] is None or analysis['rsi'] < 65:
            return '✅ MUA - MA20 > MA50, Bullish'
    return 'Chờ tín hiệu'


def place_order(symbol: str, side: str, amount_usdt: float) -> None:
    """Đặt lệnh market buy/sell trên Binance."""
    try:
        exchange = CEX_EXCHANGES['Binance']
        if side == 'buy':
            balance = exchange.fetch_balance()
            usdt_free = balance.get('USDT', {}).get('free', 0)
            if usdt_free < amount_usdt:
                msg = f"❌ Không đủ USDT. Cần {amount_usdt:.2f}, có {usdt_free:.2f}"
                print(msg)
                send_telegram(msg)
                return
            ticker = exchange.fetch_ticker(symbol)
            price = ticker['last']
            amount = amount_usdt / price
            order = exchange.create_market_buy_order(symbol, amount)
            msg = f"✅ MUA {amount:.6f} {symbol.split('/')[0]} @ {price:.6f} USDT"
            print(msg)
            send_telegram(msg)
            buy_prices[symbol] = price
        elif side == 'sell':
            balance = exchange.fetch_balance()
            amount = balance.get(symbol.split('/')[0], {}).get('free', 0)
            if amount <= 0:
                msg = f"⚠️ Không có {symbol.split('/')[0]} để bán"
                print(msg)
                send_telegram(msg)
                return
            ticker = exchange.fetch_ticker(symbol)
            price = ticker['last']
            order = exchange.create_market_sell_order(symbol, amount)
            msg = f"✅ BÁN {amount:.6f} {symbol.split('/')[0]} @ {price:.6f} USDT"
            print(msg)
            send_telegram(msg)
            if symbol in buy_prices:
                del buy_prices[symbol]
    except Exception as exc:
        msg = f"❌ Lỗi {side}: {exc}"
        print(msg)
        send_telegram(msg)


def print_report(symbol: str, cex_prices: dict, dex_data: dict | None, analysis: dict, recommendation: str):
    print('\n' + '=' * 50)
    print(f'📈 {symbol} - {datetime.now().strftime("%H:%M:%S")}')
    print('=' * 50)

    print('\nCEX Giá:')
    for name, price in cex_prices.items():
        if price:
            print(f'  {name}: {price:,.6f} USDT')

    if dex_data:
        print(f'\nDEX: {dex_data["dex"]} ({dex_data["chain"]})')
        print(f'  Giá: {dex_data["price_usd"]:.6f} USD')
        print(f'  1h: {dex_data["price_change_1h"]:+.2f}% | 24h: {dex_data["price_change_24h"]:+.2f}%')

    print(f'\nBiểu đồ (1h):')
    print(f'  Giá: {analysis["last_close"]:.6f} USDT')
    print(f'  MA20: {analysis["ma20"]:.6f}' if analysis['ma20'] else '  MA20: N/A')
    print(f'  MA50: {analysis["ma50"]:.6f}' if analysis['ma50'] else '  MA50: N/A')
    print(f'  RSI: {analysis["rsi"]:.2f}' if analysis['rsi'] else '  RSI: N/A')
    print(f'  Trend: {analysis["direction"]} ({analysis["ma_signal"]})')
    print(f'  1h: {analysis["change_1h"]:+.2f}% | 24h: {analysis["change_24h"]:+.2f}%')
    print(f'  Khuyến nghị: {recommendation}')
    print('=' * 50)


DEFAULT_SYMBOLS = ['BTC/USDT', 'ETH/USDT']

def main():
    parser = argparse.ArgumentParser(description='Crypto Bot (Termux Version)')
    parser.add_argument('--symbol', '-s', type=str, default=None, help='Symbol: BTC/USDT, ETH/USDT')
    parser.add_argument('--timeframe', '-t', type=str, default='1h', help='1m, 5m, 15m, 1h')
    parser.add_argument('--limit', '-l', type=int, default=120, help='Số nến OHLCV')
    parser.add_argument('--interval', '-i', type=int, default=60, help='Giây giữa các lần check')
    parser.add_argument('--real-trade', action='store_true', help='Trade thực tế!')
    parser.add_argument('--amount', '-a', type=float, default=10.0, help='USDT mỗi lệnh')
    args = parser.parse_args()

    if args.symbol:
        symbols = [normalize_symbol(s) for s in args.symbol.split(',') if s.strip()]
        print(f'🔎 Phân tích: {", ".join(symbols)}')
    else:
        symbols = DEFAULT_SYMBOLS

    if args.real_trade:
        print("⚠️ TRADE THỰC TẾ! Rất rủi ro!")
        confirm = input("Nhập 'y' để tiếp tục: ")
        if confirm.lower() != 'y':
            print("Hủy.")
            sys.exit(0)

    for name, exchange in CEX_EXCHANGES.items():
        try:
            if name == 'Binance':
                exchange.load_time_difference()
            exchange.load_markets()
        except Exception as exc:
            print(f'⚠️ Load {name}: {exc}')

    loop_count = 0
    while True:
        loop_count += 1
        print(f'\n▶ Vòng {loop_count} - {datetime.now().strftime("%Y-%m-%d %H:%M:%S")}')

        for symbol in symbols:
            print(f'\n➡️ Phân tích {symbol}')
            
            cex_prices = fetch_cex_ticker(symbol)
            df = fetch_cex_ohlcv(symbol, timeframe=args.timeframe, limit=args.limit)
            
            if df is None or df.empty:
                print(f'❌ Không có dữ liệu cho {symbol}')
                continue

            df = calculate_indicators(df)
            analysis = analyze_chart(df)
            recommendation = decide_signal(analysis)
            
            dex_query = symbol.split('/')[0]
            dex_data = fetch_dex_data(dex_query)

            print_report(symbol, cex_prices, dex_data, analysis, recommendation)

            # Trade signal
            binance_ticker = fetch_binance_ticker(symbol)
            if binance_ticker and analysis['ma20'] and analysis['ma50']:
                try:
                    balance = CEX_EXCHANGES['Binance'].fetch_balance()
                    eth_free = balance.get('ETH', {}).get('free', 0)
                    
                    if eth_free > 0:
                        if analysis['ma20'] < analysis['ma50'] and analysis['direction'] == 'Bearish':
                            msg = f"🔴 BÁN {symbol}: MA20 < MA50"
                            print(msg)
                            if args.real_trade:
                                place_order(symbol, 'sell', args.amount)
                    else:
                        if analysis['ma20'] > analysis['ma50'] and analysis['direction'] == 'Bullish':
                            msg = f"🟢 MUA {symbol}: MA20 > MA50"
                            print(msg)
                            if args.real_trade:
                                place_order(symbol, 'buy', args.amount)
                except Exception as e:
                    print(f"⚠️ Trade logic error: {e}")

        print(f'\n⏳ Chờ {args.interval}s...')
        time.sleep(args.interval)


if __name__ == '__main__':
    main()
