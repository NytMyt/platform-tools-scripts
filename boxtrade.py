import ccxt
import pandas as pd
import numpy as np
import time
from datetime import datetime
import os
from dotenv import load_dotenv

load_dotenv()

# ================== CẤU HÌNH ==================
API_KEY     = os.getenv("BINANCE_API_KEY")
API_SECRET  = os.getenv("BINANCE_SECRET")

USE_REAL_MONEY = False
TESTNET        = not USE_REAL_MONEY

SYMBOLS        = ["BTC/USDT", "ETH/USDT", "SOL/USDT"]
TIMEFRAME      = "5m"      # ← giảm từ 15m → 5m để phát hiện tín hiệu sớm hơn
LIMIT          = 300       # đủ để tính EMA200
INVEST_AMOUNT  = 10        # USDT mỗi lệnh

# Ngưỡng tín hiệu
RSI_OVERSOLD   = 35        # ← nới lỏng hơn 30 để bắt sóng sớm
RSI_OVERBOUGHT = 65
MIN_VOLUME_MULT = 1.3      # khối lượng nến hiện tại phải ≥ 1.3× trung bình

# ================== KẾT NỐI ==================
exchange = ccxt.binance({
    'apiKey': API_KEY,
    'secret': API_SECRET,
    'enableRateLimit': True,
    'options': {'defaultType': 'spot'},
})
if TESTNET:
    exchange.set_sandbox_mode(True)
    print("🚀 Đang chạy ở TESTNET (paper trading)")

# ================== LẤY DỮ LIỆU ==================
def fetch_data(symbol: str) -> pd.DataFrame:
    ohlcv = exchange.fetch_ohlcv(symbol, TIMEFRAME, limit=LIMIT)
    df = pd.DataFrame(ohlcv, columns=['timestamp', 'open', 'high', 'low', 'close', 'volume'])
    df['timestamp'] = pd.to_datetime(df['timestamp'], unit='ms')
    return df

# ================== CHỈ BÁO KỸ THUẬT ==================
def add_indicators(df: pd.DataFrame) -> pd.DataFrame:
    c = df['close']
    v = df['volume']

    # --- EMA nhanh/chậm (thay MA đơn giản) ---
    df['EMA9']  = c.ewm(span=9,  adjust=False).mean()
    df['EMA21'] = c.ewm(span=21, adjust=False).mean()
    df['EMA50'] = c.ewm(span=50, adjust=False).mean()
    df['EMA200']= c.ewm(span=200,adjust=False).mean()

    # --- RSI 14 ---
    delta = c.diff()
    gain  = delta.clip(lower=0).rolling(14).mean()
    loss  = (-delta.clip(upper=0)).rolling(14).mean()
    df['RSI'] = 100 - 100 / (1 + gain / loss.replace(0, np.nan))

    # --- MACD (12/26/9) ---
    ema12 = c.ewm(span=12, adjust=False).mean()
    ema26 = c.ewm(span=26, adjust=False).mean()
    df['MACD']        = ema12 - ema26
    df['MACD_signal'] = df['MACD'].ewm(span=9, adjust=False).mean()
    df['MACD_hist']   = df['MACD'] - df['MACD_signal']

    # --- Bollinger Bands (20, 2σ) ---
    ma20            = c.rolling(20).mean()
    std20           = c.rolling(20).std()
    df['BB_upper']  = ma20 + 2 * std20
    df['BB_lower']  = ma20 - 2 * std20
    df['BB_mid']    = ma20

    # --- Volume filter ---
    df['vol_avg']   = v.rolling(20).mean()
    df['vol_surge'] = v / df['vol_avg']   # > MIN_VOLUME_MULT → có tiền vào thật

    # --- ATR (14) để đặt SL/TP ---
    hl  = df['high'] - df['low']
    hc  = (df['high'] - c.shift()).abs()
    lc  = (df['low']  - c.shift()).abs()
    df['ATR'] = pd.concat([hl, hc, lc], axis=1).max(axis=1).rolling(14).mean()

    return df

# ================== TÍN HIỆU GIAO DỊCH ==================
def get_signal(df: pd.DataFrame) -> dict:
    """
    Trả về dict:
        action  : 'BUY' | 'SELL' | 'HOLD'
        strength: 0-3  (số điều kiện đồng thuận)
        reason  : list[str]
        sl_pct  : stop-loss %
        tp_pct  : take-profit %
    """
    n  = df.iloc[-1]   # nến hiện tại
    p  = df.iloc[-2]   # nến trước

    buy_pts,  buy_why  = 0, []
    sell_pts, sell_why = 0, []

    # ── 1. EMA Crossover (EMA9 cắt EMA21) ──
    if p['EMA9'] <= p['EMA21'] and n['EMA9'] > n['EMA21']:
        buy_pts += 1; buy_why.append("EMA9 cắt lên EMA21")
    if p['EMA9'] >= p['EMA21'] and n['EMA9'] < n['EMA21']:
        sell_pts += 1; sell_why.append("EMA9 cắt xuống EMA21")

    # ── 2. Xu hướng EMA50 / EMA200 (trend filter) ──
    trend_up   = n['EMA50'] > n['EMA200']
    trend_down = n['EMA50'] < n['EMA200']
    if trend_up:
        buy_pts += 1;  buy_why.append("Xu hướng tăng (EMA50>EMA200)")
    else:
        sell_pts += 1; sell_why.append("Xu hướng giảm (EMA50<EMA200)")

    # ── 3. MACD Histogram đổi dấu ──
    if p['MACD_hist'] < 0 and n['MACD_hist'] >= 0:
        buy_pts += 1;  buy_why.append("MACD Histogram đổi dương")
    if p['MACD_hist'] > 0 and n['MACD_hist'] <= 0:
        sell_pts += 1; sell_why.append("MACD Histogram đổi âm")

    # ── 4. RSI ──
    if n['RSI'] < RSI_OVERSOLD:
        buy_pts += 1;  buy_why.append(f"RSI quá bán ({n['RSI']:.1f})")
    if n['RSI'] > RSI_OVERBOUGHT:
        sell_pts += 1; sell_why.append(f"RSI quá mua ({n['RSI']:.1f})")

    # ── 5. Bollinger Bands ──
    if n['close'] < n['BB_lower']:
        buy_pts += 1;  buy_why.append("Giá dưới Bollinger dưới")
    if n['close'] > n['BB_upper']:
        sell_pts += 1; sell_why.append("Giá trên Bollinger trên")

    # ── 6. Volume xác nhận ──
    vol_ok = n['vol_surge'] >= MIN_VOLUME_MULT

    # ── Quyết định (cần ≥ 2 điểm + volume) ──
    atr    = n['ATR']
    price  = n['close']
    sl_pct = round(1.5 * atr / price * 100, 2)   # SL = 1.5× ATR
    tp_pct = round(3.0 * atr / price * 100, 2)   # TP = 3.0× ATR (R:R = 1:2)

    if buy_pts >= 2 and (trend_up or buy_pts >= 3) and vol_ok:
        return dict(action='BUY',  strength=buy_pts,
                    reason=buy_why,  sl_pct=sl_pct, tp_pct=tp_pct)
    if sell_pts >= 2 and (trend_down or sell_pts >= 3) and vol_ok:
        return dict(action='SELL', strength=sell_pts,
                    reason=sell_why, sl_pct=sl_pct, tp_pct=tp_pct)
    return dict(action='HOLD', strength=0, reason=[], sl_pct=0, tp_pct=0)

# ================== ĐẶT LỆNH ==================
def place_order(symbol: str, side: str, amount_usdt: float, sig: dict):
    try:
        price  = exchange.fetch_ticker(symbol)['last']
        amount = amount_usdt / price

        if USE_REAL_MONEY:
            if side == 'buy':
                order = exchange.create_market_buy_order(symbol, amount)
            else:
                order = exchange.create_market_sell_order(symbol, amount)
            print(f"  ✅ Lệnh {side.upper()} thật: {order}")
        else:
            sl_price = price * (1 - sig['sl_pct'] / 100) if side == 'buy' else price * (1 + sig['sl_pct'] / 100)
            tp_price = price * (1 + sig['tp_pct'] / 100) if side == 'buy' else price * (1 - sig['tp_pct'] / 100)
            print(f"  🧪 TEST {side.upper()} {amount:.4f} {symbol} @ {price:.2f}")
            print(f"     SL={sl_price:.2f} ({sig['sl_pct']}%)  |  TP={tp_price:.2f} ({sig['tp_pct']}%)")
    except Exception as e:
        print(f"  ❌ Lỗi đặt lệnh: {e}")

# ================== IN BẢNG TÓM TẮT ==================
def print_summary(symbol: str, df: pd.DataFrame, sig: dict):
    n = df.iloc[-1]
    arrow = {'BUY': '🟢 MUA', 'SELL': '🔴 BÁN', 'HOLD': '⏳ GIỮ'}[sig['action']]
    print(f"\n  Giá        : {n['close']:.4f}  |  RSI: {n['RSI']:.1f}")
    print(f"  EMA9/21/50 : {n['EMA9']:.2f} / {n['EMA21']:.2f} / {n['EMA50']:.2f}")
    print(f"  MACD hist  : {n['MACD_hist']:.4f}")
    print(f"  BB         : {n['BB_lower']:.2f} ─ {n['BB_upper']:.2f}")
    print(f"  Vol surge  : {n['vol_surge']:.2f}×  |  ATR: {n['ATR']:.4f}")
    print(f"  Xu hướng   : {'🔼 TĂNG' if n['EMA50'] > n['EMA200'] else '🔽 GIẢM'}")
    print(f"  ➤ Tín hiệu : {arrow}  (điểm {sig['strength']}/6)")
    if sig['reason']:
        for r in sig['reason']:
            print(f"    • {r}")

# ================== VÒNG LẶP CHÍNH ==================
print("🚀 PhuocCryptoBot v2 đang khởi động...")
print(f"   Khung thời gian : {TIMEFRAME}  |  Chu kỳ kiểm tra: 60s")
print(f"   Cặp theo dõi    : {', '.join(SYMBOLS)}\n")

while True:
    scan_time = datetime.now().strftime('%H:%M:%S')
    print(f"\n{'═'*60}")
    print(f"  🔍 Quét thị trường lúc {scan_time}")
    print(f"{'═'*60}")

    for symbol in SYMBOLS:
        try:
            print(f"\n📊 {symbol}")
            df  = fetch_data(symbol)
            df  = add_indicators(df)
            sig = get_signal(df)

            print_summary(symbol, df, sig)

            if sig['action'] in ('BUY', 'SELL'):
                place_order(symbol, sig['action'].lower(), INVEST_AMOUNT, sig)

        except Exception as e:
            print(f"  ⚠️  Lỗi {symbol}: {e}")

    print(f"\n⏳ Chờ 60 giây...")
    time.sleep(60)