import argparse
import io
import os
import sys
import tempfile
import time
from datetime import datetime

import ccxt
import matplotlib
matplotlib.use('Agg')
import matplotlib.dates as mdates
import matplotlib.pyplot as plt
from matplotlib.patches import Rectangle
import pandas as pd
import requests
from dotenv import load_dotenv

load_dotenv()


buy_prices = {}  # Lưu giá mua trung bình cho mỗi symbol để tối ưu lợi nhuận
symbol_chart_cycles = {}  # Đếm chu kỳ để gửi chart định kỳ
CHART_UPDATE_INTERVAL = 3  # Gửi chart mỗi 3 vòng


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

# ⭐ Load Telegram tokens - strip whitespace & handle both TELEGRAM_BOT_TOKEN và TELEGRAM_TOKEN
TELEGRAM_TOKEN = (os.getenv('TELEGRAM_BOT_TOKEN') or os.getenv('TELEGRAM_TOKEN') or '').strip()
TELEGRAM_CHAT_ID = (os.getenv('TELEGRAM_CHAT_ID') or '').strip()

# Debug: In ra để check
print(f"🔍 Debug Telegram:")
print(f"   TELEGRAM_TOKEN: {TELEGRAM_TOKEN[:20]}... (length={len(TELEGRAM_TOKEN)})")
print(f"   TELEGRAM_CHAT_ID: {TELEGRAM_CHAT_ID} (type={type(TELEGRAM_CHAT_ID).__name__})")

if not TELEGRAM_TOKEN or not TELEGRAM_CHAT_ID:
    print("⚠️ CẢNH BÁO: Telegram API không được cấu hình đủ! Không thể gửi message.")


def normalize_symbol(symbol: str) -> str:
    symbol = symbol.strip().upper()
    if '/' in symbol:
        return symbol
    if symbol.endswith('USDT') or symbol.endswith('USD'):
        return symbol
    return f'{symbol}/USDT'


def escape_markdown(text: str) -> str:
    """Escape special characters for Telegram Markdown v2."""
    special_chars = r'_[]()~`>#+-=|{}.!'
    for char in special_chars:
        text = text.replace(char, f'\\{char}')
    return text


def fetch_cex_ticker(symbol: str) -> dict[str, float]:
    prices = {}
    for name, exchange in CEX_EXCHANGES.items():
        try:
            ticker = exchange.fetch_ticker(symbol)
            last = ticker.get('last') or ticker.get('bid') or ticker.get('ask')
            prices[name] = float(last)
        except Exception as exc:
            prices[name] = None
            print(f'⚠️ Không lấy được giá CEX {name} cho {symbol}: {exc}')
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
        print(f'⚠️ Không lấy được ticker Binance cho {symbol}: {exc}')
        return None


def fetch_cex_ohlcv(symbol: str, timeframe: str = '1h', limit: int = 120) -> pd.DataFrame | None:
    exchange = CEX_EXCHANGES['Binance']
    try:
        ohlcv = exchange.fetch_ohlcv(symbol, timeframe=timeframe, limit=limit)
        df = pd.DataFrame(ohlcv, columns=['timestamp', 'open', 'high', 'low', 'close', 'volume'])
        df['timestamp'] = pd.to_datetime(df['timestamp'], unit='ms')
        return df
    except Exception as exc:
        print(f'❌ Lỗi fetch OHLCV từ Binance cho {symbol}: {exc}')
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
    prev = df.iloc[-2] if len(df) >= 2 else last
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


def plot_candles(df: pd.DataFrame, symbol: str, candles: int = 60) -> io.BytesIO:
    df = df.tail(candles).copy()
    if df.empty:
        raise ValueError('Không có dữ liệu nến để vẽ biểu đồ.')

    df = df.reset_index(drop=True)
    dates = mdates.date2num(df['timestamp'])
    fig, ax = plt.subplots(figsize=(10, 6))
    width = 0.0005 * (dates.max() - dates.min() + 1)
    for idx, row in df.iterrows():
        color = 'green' if row['close'] >= row['open'] else 'red'
        x = dates[idx]
        low, high = row['low'], row['high']
        open_, close = row['open'], row['close']
        ax.vlines(x, low, high, color=color, linewidth=1)
        rect = Rectangle(
            (x - width / 2, min(open_, close)),
            width,
            max(abs(close - open_), 0.0000001),
            color=color,
            linewidth=0,
        )
        ax.add_patch(rect)

    ax.xaxis_date()
    ax.xaxis.set_major_formatter(mdates.DateFormatter('%H:%M'))
    fig.autofmt_xdate(rotation=45)
    ax.set_title(f'{symbol} - Candlestick {len(df)} nến')
    ax.set_ylabel('Giá (USDT)')
    ax.grid(True, linestyle='--', alpha=0.4)
    plt.tight_layout()

    buf = io.BytesIO()
    fig.savefig(buf, format='png')
    plt.close(fig)
    buf.seek(0)
    return buf


def fetch_dex_data(query: str) -> dict | None:
    url = DEX_SEARCH_URL.format(requests.utils.quote(query))
    try:
        response = requests.get(url, timeout=15)
        response.raise_for_status()
        data = response.json()
        pairs = data.get('pairs') or []
        if not pairs:
            print(f'⚠️ Không tìm thấy DEX pair cho {query}')
            return None

        token = query.split('/')[0].upper()
        stable_pairs = [p for p in pairs if p.get('quoteToken', {}).get('symbol') in ('USDT', 'USDC', 'BUSD')]
        pair = stable_pairs[0] if stable_pairs else pairs[0]

        return {
            'chain': pair.get('chainId') or pair.get('chain') or 'unknown',
            'dex': pair.get('dexId') or pair.get('dex') or 'dex',
            'pair': pair.get('pair') or pair.get('pairAddress') or 'unknown',
            'price_usd': float(pair.get('priceUsd', 0) or 0),
            'price_change_1h': float(pair.get('priceChange1h', 0) or 0),
            'price_change_24h': float(pair.get('priceChange24h', 0) or 0),
            'liquidity_usd': float(pair.get('liquidityUsd', 0) or 0),
            'quote_symbol': pair.get('quoteToken', {}).get('symbol', ''),
            'base_symbol': pair.get('baseToken', {}).get('symbol', token),
            'pair_url': pair.get('pairAddress') or '',
        }
    except Exception as exc:
        print(f'❌ Lỗi fetch DEX data: {exc}')
        return None


def format_percentage(value: float | None) -> str:
    if value is None or pd.isna(value):
        return 'N/A'
    return f'{value:+.2f}%'


def send_telegram(message: str) -> None:
    if not TELEGRAM_TOKEN or not TELEGRAM_CHAT_ID:
        print(f"⚠️ Telegram không có token/chat_id, không gửi: {message[:50]}...")
        return
    try:
        # Đảm bảo chat_id là số nguyên
        chat_id = int(TELEGRAM_CHAT_ID) if isinstance(TELEGRAM_CHAT_ID, str) else TELEGRAM_CHAT_ID
        
        response = requests.post(
            f'https://api.telegram.org/bot{TELEGRAM_TOKEN}/sendMessage',
            data={
                'chat_id': chat_id,
                'text': message,
                'parse_mode': 'Markdown',  # Dùng Markdown thay vì HTML
            },
            timeout=15,
        )
        if response.status_code == 200:
            print(f"✅ Gửi Telegram OK: {message[:50]}...")
        else:
            print(f"❌ Telegram trả về {response.status_code}: {response.text[:200]}")
    except ValueError as ve:
        print(f"❌ Lỗi chat_id không hợp lệ: {TELEGRAM_CHAT_ID} - {ve}")
    except Exception as exc:
        print(f'❌ Lỗi gửi Telegram: {exc}')


def send_telegram_photo(photo: io.BytesIO, caption: str) -> None:
    if not TELEGRAM_TOKEN or not TELEGRAM_CHAT_ID:
        print(f"⚠️ Telegram không có token/chat_id, không gửi photo")
        return
    try:
        # Đảm bảo chat_id là số nguyên
        chat_id = int(TELEGRAM_CHAT_ID) if isinstance(TELEGRAM_CHAT_ID, str) else TELEGRAM_CHAT_ID
        
        photo.seek(0)
        files = {'photo': ('chart.png', photo, 'image/png')}
        data = {
            'chat_id': chat_id,
            'caption': caption,
            'parse_mode': 'Markdown',  # Dùng Markdown thay vì HTML
        }
        response = requests.post(
            f'https://api.telegram.org/bot{TELEGRAM_TOKEN}/sendPhoto',
            data=data,
            files=files,
            timeout=30,
        )
        if response.status_code == 200:
            print(f"✅ Gửi Telegram photo OK")
        else:
            print(f"❌ Telegram photo trả về {response.status_code}: {response.text[:200]}")
    except ValueError as ve:
        print(f"❌ Lỗi chat_id không hợp lệ: {TELEGRAM_CHAT_ID} - {ve}")
    except Exception as exc:
        print(f'❌ Lỗi gửi Telegram photo: {exc}')


def decide_signal(analysis: dict) -> str:
    if analysis['rsi'] is not None and analysis['rsi'] > 70:
        return '🚫 Không nên mua (RSI đang quá mua).'
    if analysis['ma20'] is None or analysis['ma50'] is None:
        return '⚠️ Chưa đủ dữ liệu để ra khuyến nghị.'
    if analysis['ma20'] > analysis['ma50'] and analysis['direction'] == 'Bullish':
        if analysis['rsi'] is None or analysis['rsi'] < 65:
            return '✅ Nên mua khi giá trên MA50 và xu hướng tăng.'
    return '🟡 Không nên mua ngay. Chờ tín hiệu rõ ràng hơn.'


def place_order(symbol: str, side: str, amount_usdt: float) -> None:
    """Đặt lệnh market buy/sell trên Binance."""
    try:
        exchange = CEX_EXCHANGES['Binance']
        
        # Lấy thông tin market để check minimum amount
        market = exchange.market(symbol)
        min_amount = market.get('limits', {}).get('amount', {}).get('min', 0.0001)
        
        if side == 'buy':
            # Kiểm tra số dư USDT
            balance = exchange.fetch_balance()
            usdt_free = balance.get('USDT', {}).get('free', 0)
            if usdt_free < amount_usdt:
                msg = f"❌ Không đủ USDT để mua {symbol}. Cần {amount_usdt:.2f} USDT, có {usdt_free:.2f} USDT."
                print(msg)
                send_telegram(msg)
                return
            # Tính amount ETH từ USDT
            ticker = exchange.fetch_ticker(symbol)
            price = ticker['last']
            amount = amount_usdt / price
            
            # Check minimum amount
            if amount < min_amount:
                msg = f"⚠️ Số lượng {amount:.8f} {symbol.split('/')[0]} < minimum {min_amount:.8f}"
                print(msg)
                send_telegram(msg)
                return
            
            order = exchange.create_market_buy_order(symbol, amount)
            fee_cost = order.get('fee', {}).get('cost', 0)
            fee_currency = order.get('fee', {}).get('currency', 'USDT')
            msg = f"✅ Đã MUA {amount:.6f} {symbol.split('/')[0]} @ ~{price:.6f} USDT (tổng {amount_usdt:.2f} USDT, phí {fee_cost:.4f} {fee_currency})"
            print(msg)
            send_telegram(msg)
            # Lưu giá mua
            buy_prices[symbol] = price
            
        elif side == 'sell':
            # Bán toàn bộ ETH hiện có
            balance = exchange.fetch_balance()
            amount = balance.get(symbol.split('/')[0], {}).get('free', 0)
            
            if amount <= 0:
                msg = f"⚠️ Không có {symbol.split('/')[0]} để bán."
                print(msg)
                send_telegram(msg)
                return
            
            # Check minimum amount trước khi bán
            if amount < min_amount:
                msg = f"⚠️ Số dư {amount:.8f} {symbol.split('/')[0]} < minimum {min_amount:.8f} - không thể bán"
                print(msg)
                send_telegram(msg)
                return
            
            ticker = exchange.fetch_ticker(symbol)
            price = ticker['last']
            
            # Check lợi nhuận để tránh lỗ phí
            if symbol in buy_prices:
                fee_estimate = price * 0.002  # 0.1% mua + 0.1% bán
                min_sell_price = buy_prices[symbol] + fee_estimate
                if price < min_sell_price:
                    msg = f"⚠️ Không bán {symbol} vì giá {price:.6f} < min {min_sell_price:.6f} (tránh lỗ phí)"
                    print(msg)
                    send_telegram(msg)
                    return
            
            order = exchange.create_market_sell_order(symbol, amount)
            fee_cost = order.get('fee', {}).get('cost', 0)
            fee_currency = order.get('fee', {}).get('currency', symbol.split('/')[0])
            total_usdt = amount * price
            msg = f"✅ Đã BÁN {amount:.6f} {symbol.split('/')[0]} @ ~{price:.6f} USDT (tổng ~{total_usdt:.2f} USDT, phí {fee_cost:.6f} {fee_currency})"
            print(msg)
            send_telegram(msg)
            # Xóa giá mua sau bán
            if symbol in buy_prices:
                del buy_prices[symbol]
        else:
            msg = f"❌ Lệnh không hợp lệ: {side}"
            print(msg)
            send_telegram(msg)
    except Exception as exc:
        msg = f"❌ Lỗi đặt lệnh {side} {symbol}: {exc}"
        print(msg)
        send_telegram(msg)


def determine_trade_action(analysis: dict, binance_ticker: dict[str, float] | None, eth_free: float, min_amount: float = 0.0001) -> str | None:
    """Xác định tín hiệu giao dịch dựa trên phân tích."""
    if binance_ticker is None:
        return None
    bid = binance_ticker.get('bid')
    ask = binance_ticker.get('ask')
    if bid is None or ask is None:
        return None

    ma20 = analysis.get('ma20')
    ma50 = analysis.get('ma50')
    rsi = analysis.get('rsi')
    direction = analysis.get('direction')

    if ma20 is None or ma50 is None:
        return None

    # ✅ TRƯỜNG HỢP 1: Có ETH, xem có nên bán không?
    if eth_free > 0:
        # QUAN TRỌNG: Nếu số dư < minimum amount, KHÔNG BÁN
        if eth_free < min_amount:
            print(f"⏸️ Có {eth_free:.8f} ETH nhưng < minimum {min_amount:.8f} - không bán")
            return None
        
        # Check tín hiệu bán
        if ma20 < ma50 and direction == 'Bearish' and ask <= ma20:
            if rsi is None or rsi > 30:
                return '🔴 BÁN - Giá ask chạm MA20 và xu hướng giảm.'
    
    # ❌ TRƯỜNG HỢP 2: Không có ETH, xem có nên mua không?
    else:
        if ma20 > ma50 and direction == 'Bullish' and bid >= ma20:
            if rsi is None or rsi < 70:
                return '🟢 MUA - Giá bid chạm MA20 và xu hướng tăng.'

    return None


def print_report(symbol: str, cex_prices: dict[str, float], dex_data: dict | None, analysis: dict, recommendation: str, timeframe: str, action: str | None):
    print('\n' + '=' * 60)
    print(f'📈 Crypto Analysis Bot - {symbol}')
    print(f'📅 {datetime.now().strftime("%Y-%m-%d %H:%M:%S")}')
    print('=' * 60)

    print('\nCEX Prices:')
    for name, price in cex_prices.items():
        if price is None:
            print(f'  - {name}: Không có dữ liệu')
        else:
            print(f'  - {name}: {price:,.6f} USDT')

    if dex_data:
        print('\nDEX Price:')
        print(f"  - DEX      : {dex_data['dex']} ({dex_data['chain']})")
        print(f"  - Pair     : {dex_data['base_symbol']}/{dex_data['quote_symbol']}")
        print(f"  - Giá USD  : {dex_data['price_usd']:.6f}")
        print(f"  - 1h change: {format_percentage(dex_data['price_change_1h'])}")
        print(f"  - 24h change: {format_percentage(dex_data['price_change_24h'])}")
        print(f"  - Thanh khoản: {dex_data['liquidity_usd']:,.0f} USD")
    else:
        print('\nDEX Price: Không tìm thấy dữ liệu DEX hợp lệ.\n')

    print(f'\nChart analysis (Binance {timeframe}):')
    print(f"  - Giá hiện tại: {analysis['last_close']:.6f} USDT")
    print(f"  - MA20: {analysis['ma20']:.6f} USDT" if analysis['ma20'] is not None else '  - MA20: N/A')
    print(f"  - MA50: {analysis['ma50']:.6f} USDT" if analysis['ma50'] is not None else '  - MA50: N/A')
    print(f"  - RSI: {analysis['rsi']:.2f}" if analysis['rsi'] is not None else '  - RSI: N/A')
    print(f"  - Trend: {analysis['direction']} ({analysis['ma_signal']})")
    print(f"  - 1h change: {format_percentage(analysis['change_1h'])}")
    print(f"  - 24h change: {format_percentage(analysis['change_24h'])}")
    print(f"  - Khuyến nghị: {recommendation}")
    if action:
        print(f"  - Lệnh đề xuất: {action}")

    if dex_data and cex_prices:
        cex_values = [p for p in cex_prices.values() if p is not None]
        if cex_values:
            cex_avg = sum(cex_values) / len(cex_values)
            dex_price = dex_data['price_usd']
            diff_pct = (dex_price - cex_avg) / cex_avg * 100 if cex_avg else 0
            print(f"\nCEX average: {cex_avg:,.6f} USDT")
            print(f"DEX vs CEX diff: {diff_pct:+.2f}%")

    print('=' * 60 + '\n')


DEFAULT_SYMBOLS = ['BTC/USDT', 'ETH/USDT']

def main():
    parser = argparse.ArgumentParser(description='Crypto analysis bot: CEX + DEX giá và biểu đồ')
    parser.add_argument('--symbol', '-s', type=str, default=None, help='Ví dụ: BTC/USDT hoặc ETH/USDT. Nếu để trống sẽ chạy BTC/USDT và ETH/USDT.')
    parser.add_argument('--timeframe', '-t', type=str, default='1m', help='Ví dụ: 1m, 5m, 15m, 1h')
    parser.add_argument('--limit', '-l', type=int, default=120, help='Số lượng nến OHLCV để lấy')
    parser.add_argument('--interval', '-i', type=int, default=60, help='Số giây giữa các vòng phân tích liên tiếp')
    parser.add_argument('--real-trade', action='store_true', help='Bật chế độ trade thực tế trên Binance (rất rủi ro!)')
    parser.add_argument('--amount', '-a', type=float, default=10.0, help='Số USDT để trade mỗi lệnh (mặc định 10)')
    args = parser.parse_args()

    if args.symbol:
        symbols = [normalize_symbol(s) for s in args.symbol.split(',') if s.strip()]
        print(f'🔎 Phân tích {", ".join(symbols)} trên CEX và DEX...')
    else:
        symbols = DEFAULT_SYMBOLS
        print('🔎 Chạy mặc định: liệt kê và phân tích BTC/USDT và ETH/USDT.')

    if args.real_trade:
        print("⚠️ ⚠️ ⚠️ CHẾ ĐỘ TRADE THỰC TẾ ĐÃ BẬT! Rất rủi ro, đảm bảo bạn hiểu rõ.")
        print(f"   Sẽ trade {args.amount} USDT mỗi lệnh trên Binance.")
        confirm = input("Bạn có chắc chắn muốn tiếp tục? (y/N): ")
        if confirm.lower() != 'y':
            print("Đã hủy.")
            sys.exit(0)

    for name, exchange in CEX_EXCHANGES.items():
        try:
            if name == 'Binance':
                exchange.load_time_difference()
            exchange.load_markets()
        except Exception as exc:
            print(f'⚠️ Không load markets {name}: {exc}')

    loop_count = 0
    while True:
        loop_count += 1
        print(f'\n===== VÒNG #{loop_count} - {datetime.now().strftime("%Y-%m-%d %H:%M:%S")} =====')

        for symbol in symbols:
            print(f'\n➡️ Bắt đầu phân tích {symbol}')
            cex_prices = fetch_cex_ticker(symbol)
            df = fetch_cex_ohlcv(symbol, timeframe=args.timeframe, limit=args.limit)
            if df is None or df.empty:
                print(f'❌ Không thể phân tích biểu đồ cho {symbol} vì không lấy được OHLCV.')
                continue

            df = calculate_indicators(df)
            analysis = analyze_chart(df)
            recommendation = decide_signal(analysis)
            binance_ticker = fetch_binance_ticker(symbol)
            # Check balance ETH
            balance = CEX_EXCHANGES['Binance'].fetch_balance()
            eth_free = balance.get('ETH', {}).get('free', 0)
            
            # Lấy minimum amount requirement từ market
            try:
                market = CEX_EXCHANGES['Binance'].market(symbol)
                min_amount = market.get('limits', {}).get('amount', {}).get('min', 0.0001)
            except Exception as e:
                min_amount = 0.0001
                print(f"⚠️ Không lấy được min_amount, dùng default 0.0001: {e}")
            
            print(f"📊 {symbol}: ETH free = {eth_free:.8f}, min_amount = {min_amount:.8f}")
            
            trade_action = determine_trade_action(analysis, binance_ticker, eth_free, min_amount)

            dex_query = symbol.split('/')[0]
            dex_data = fetch_dex_data(dex_query)

            print_report(symbol, cex_prices, dex_data, analysis, recommendation, args.timeframe, trade_action)
            if binance_ticker is not None:
                print(f"📌 Binance bid: {binance_ticker['bid']:,.6f} | ask: {binance_ticker['ask']:,.6f} | last: {binance_ticker['last']:,.6f}")

            # ⭐ LUÔN gửi status message (dù --real-trade hay không)
            usdt_free = balance.get('USDT', {}).get('free', 0)
            
            # Xác định status: nếu ETH < minimum thì xem như không có, chờ mua
            if eth_free >= min_amount:
                status = "Đang chờ BÁN ETH"
            else:
                status = f"Chờ MUA ETH (hiện có {eth_free:.8f}, < minimum {min_amount:.8f})"
            
            msg = f"📊 Vòng {loop_count}: {symbol} - ETH {eth_free:.8f}, USDT {usdt_free:.2f}, {status}"
            send_telegram(msg)
            print(msg)

            # Initialize cycle counter for this symbol
            if symbol not in symbol_chart_cycles:
                symbol_chart_cycles[symbol] = 0
            symbol_chart_cycles[symbol] += 1
            
            try:
                chart_img = plot_candles(df, symbol, candles=min(args.limit, 60))
                
                # Send chart every N cycles or when trade action detected
                should_send_chart = (symbol_chart_cycles[symbol] % CHART_UPDATE_INTERVAL == 0) or (trade_action is not None)
                
                if should_send_chart:
                    # Build comprehensive caption with detailed analysis
                    caption = (
                        f"📊 *{symbol}* - Vòng {loop_count}\n"
                        f"━━━━━━━━━━━━━━━━━━━━━━━\n"
                    )
                    
                    if binance_ticker is not None:
                        caption += (
                            f"💰 *GIÁ HIỆN TẠI*\n"
                            f"Bid: {binance_ticker['bid']:,.6f}$\n"
                            f"Ask: {binance_ticker['ask']:,.6f}$\n"
                            f"Last: {analysis['last_close']:,.6f}$\n"
                            f"━━━━━━━━━━━━━━━━━━━━━━━\n"
                        )
                    
                    caption += (
                        f"📈 *CHỈ BÁO KĨ THUẬT*\n"
                        f"MA20: {f'{analysis['ma20']:.6f}' if analysis['ma20'] is not None else 'N/A'}$\n"
                        f"MA50: {f'{analysis['ma50']:.6f}' if analysis['ma50'] is not None else 'N/A'}$\n"
                        f"RSI: {f'{analysis['rsi']:.2f}' if analysis['rsi'] is not None else 'N/A'}\n"
                        f"Xu hướng: {analysis['direction']}\n"
                        f"Signal: {analysis['ma_signal']}\n"
                        f"━━━━━━━━━━━━━━━━━━━━━━━\n"
                        f"📉 *THAY ĐỔI GIÁ*\n"
                        f"1h: {format_percentage(analysis['change_1h'])}\n"
                        f"24h: {format_percentage(analysis['change_24h'])}\n"
                        f"━━━━━━━━━━━━━━━━━━━━━━━\n"
                        f"💾 *SỐ DƯ*\n"
                        f"ETH: {eth_free:.8f}\n"
                        f"USDT: {usdt_free:.2f}$\n"
                        f"━━━━━━━━━━━━━━━━━━━━━━━\n"
                    )
                    
                    if trade_action:
                        caption += f"🚨 *CẢNH BÁO*\n{trade_action}\n━━━━━━━━━━━━━━━━━━━━━━━\n"
                    
                    caption += f"⚡ *KHUYẾN NGHỊ*\n{recommendation}\n"
                    
                    if dex_data:
                        caption += (
                            f"━━━━━━━━━━━━━━━━━━━━━━━\n"
                            f"🌐 *DEX*\n"
                            f"Sàn: {dex_data['dex']} ({dex_data['chain']})\n"
                            f"Giá: {dex_data['price_usd']:.6f}$\n"
                            f"1h: {format_percentage(dex_data['price_change_1h'])}\n"
                            f"24h: {format_percentage(dex_data['price_change_24h'])}"
                        )
                    
                    send_telegram_photo(chart_img, caption)
                    print(f"📊 Gửi biểu đồ {symbol} - chu kỳ {symbol_chart_cycles[symbol]}")
                    
                    # Send alert notification when trade action detected
                    if trade_action is not None:
                        print(f"✅ Trade action detected: {trade_action}")
                        alert_msg = f"🚨 *CẢNH BÁO {symbol}*\n{trade_action}\n\nETH: {eth_free:.8f} | USDT: {usdt_free:.2f}$"
                        send_telegram(alert_msg)
                        print(f"🚨 Đã gửi cảnh báo {symbol}")
                        
                        if args.real_trade:
                            if 'MUA' in trade_action:
                                place_order(symbol, 'buy', args.amount)
                            elif 'BÁN' in trade_action:
                                place_order(symbol, 'sell', args.amount)
                else:
                    print(f"⏳ Chờ chu kỳ ({symbol_chart_cycles[symbol]}/{CHART_UPDATE_INTERVAL})")
                    
            except Exception as exc:
                print(f'❌ Lỗi tạo/gửi biểu đồ: {exc}')
        time.sleep(args.interval)


if __name__ == '__main__':
    main()
