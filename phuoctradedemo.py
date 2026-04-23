# =====================================================
# PhuocCryptoBot - Fix dữ liệu giá Solana (GeckoTerminal Pool + Fallback)
# =====================================================

import ccxt
import pandas as pd
from datetime import datetime
from sklearn.linear_model import LinearRegression
import matplotlib.pyplot as plt
import os
import asyncio
import nest_asyncio
import yaml
import requests
from dotenv import load_dotenv
from telegram import Bot
import warnings
warnings.filterwarnings("ignore")  # Ẩn warning LinearRegression

nest_asyncio.apply()
load_dotenv()

# ================== CẤU HÌNH ==================
API_KEY = os.getenv("BINANCE_API_KEY")
API_SECRET = os.getenv("BINANCE_SECRET")
TELEGRAM_TOKEN = os.getenv("TELEGRAM_BOT_TOKEN")
TELEGRAM_CHAT_ID = os.getenv("TELEGRAM_CHAT_ID")

USE_REAL_MONEY = False
TESTNET = True if not USE_REAL_MONEY else False

TIMEFRAME = "15m"
LIMIT = 150   # Giảm xuống một chút để ổn định hơn
INVEST_AMOUNT = 10

CONFIG_FILE = "tokens_config.yaml"

if not os.path.exists(CONFIG_FILE):
    print(f"❌ Không tìm thấy {CONFIG_FILE}!")
    exit()

with open(CONFIG_FILE, "r", encoding="utf-8") as f:
    config = yaml.safe_load(f)

TOKENS = config.get("tokens", {})
print(f"✅ Đã tải {len(TOKENS)} token từ config")

exchange = ccxt.binance({'apiKey': API_KEY, 'secret': API_SECRET, 'enableRateLimit': True, 'options': {'defaultType': 'spot'}})
if TESTNET: exchange.set_sandbox_mode(True)

telegram_bot = Bot(token=TELEGRAM_TOKEN) if TELEGRAM_TOKEN and TELEGRAM_CHAT_ID else None

async def send_telegram(message: str):
    if telegram_bot and TELEGRAM_CHAT_ID:
        try:
            await telegram_bot.send_message(chat_id=TELEGRAM_CHAT_ID, text=message, parse_mode='Markdown')
        except: pass

# ================== LẤY DỮ LIỆU GIÁ SOLANA (CẢI TIẾN) ==================
def get_main_pool_address(contract):
    """Tìm pool Raydium có volume cao nhất"""
    try:
        url = f"https://api.geckoterminal.com/api/v2/networks/solana/tokens/{contract}/pools"
        response = requests.get(url, timeout=15)
        if response.status_code == 200:
            pools = response.json().get("data", [])
            if pools:
                # Lấy pool có volume 24h cao nhất
                best_pool = max(pools, key=lambda x: float(x["attributes"].get("volume_usd_h24", 0) or 0))
                pool_addr = best_pool["attributes"]["address"]
                volume = best_pool["attributes"].get("volume_usd_h24", 0)
                print(f"✅ Tìm thấy pool: {pool_addr[:8]}... (Vol ~${volume})")
                return pool_addr
    except Exception as e:
        print(f"❌ Lỗi tìm pool: {e}")
    return None

def fetch_data_solana(contract):
    pool = get_main_pool_address(contract)
    if not pool:
        print(f"⚠️ Không tìm thấy pool hợp lệ cho contract {contract[:12]}...")
        return None

    try:
        # Lấy OHLCV từ pool
        url = f"https://api.geckoterminal.com/api/v2/networks/solana/pools/{pool}/ohlcv/minute?aggregate=15"
        response = requests.get(url, timeout=15)
        
        if response.status_code == 200:
            ohlcv_list = response.json()["data"]["attributes"]["ohlcv_list"]
            if len(ohlcv_list) > 0:
                df = pd.DataFrame(ohlcv_list, columns=["timestamp", "open", "high", "low", "close", "volume"])
                df["timestamp"] = pd.to_datetime(df["timestamp"], unit="s")
                print(f"✅ Lấy thành công {len(df)} nến từ pool cho contract {contract[:8]}...")
                return df.tail(LIMIT)
    except Exception as e:
        print(f"❌ Lỗi lấy OHLCV: {e}")
    
    print(f"⚠️ Không lấy được dữ liệu OHLCV cho pool {pool[:8]}...")
    return None

def fetch_data_binance(symbol):
    try:
        ohlcv = exchange.fetch_ohlcv(symbol, TIMEFRAME, limit=LIMIT)
        df = pd.DataFrame(ohlcv, columns=['timestamp', 'open', 'high', 'low', 'close', 'volume'])
        df['timestamp'] = pd.to_datetime(df['timestamp'], unit='ms')
        return df
    except:
        return None

# ================== PHÂN TÍCH ==================
def calculate_indicators(df):
    if df is None or len(df) < 30: return None
    df['MA20'] = df['close'].rolling(20).mean()
    df['MA50'] = df['close'].rolling(50).mean()
    delta = df['close'].diff()
    gain = delta.where(delta > 0, 0).rolling(14).mean()
    loss = -delta.where(delta < 0, 0).rolling(14).mean()
    rs = gain / loss
    df['RSI'] = 100 - (100 / (1 + rs))
    return df

def predict_price(df, token_name, steps=5):
    if df is None or len(df) == 0:
        return None, "❌ Không có dữ liệu giá"
    df = df.copy()
    df['time_index'] = range(len(df))
    model = LinearRegression().fit(df[['time_index']], df['close'])
    preds = model.predict([[len(df) + i] for i in range(steps)])
    current = df['close'].iloc[-1]
    msg = f"🔮 *Dự đoán {token_name}*\nGiá hiện tại: `{current:.8f}`\n"
    for i, p in enumerate(preds, 1):
        trend = "📈" if p > current else "📉"
        msg += f"Nến +{i}: `{p:.8f}` {trend}\n"
    return preds, msg

def trading_signal(df):
    if df is None or len(df) < 2: return False, False
    last = df.iloc[-1]
    prev = df.iloc[-2]
    buy = (last.get('MA20') > last.get('MA50')) and (prev.get('MA20') <= prev.get('MA50'))
    sell = (last.get('MA20') < last.get('MA50')) and (prev.get('MA20') >= prev.get('MA50'))
    if 'RSI' in last and pd.notna(last['RSI']):
        if last['RSI'] > 70: sell = True
        if last['RSI'] < 30: buy = True
    return buy, sell

# ================== MAIN LOOP ==================
async def main():
    await send_telegram("✅ *PhuocCryptoBot đã khởi động lại*\nĐã tối ưu lấy dữ liệu Solana!")
    print("🚀 Bot đang chạy...")

    while True:
        for token_name, info in TOKENS.items():
            chain = info.get("chain", "binance")
            symbol = info.get("symbol")
            contract = info.get("contract")

            print(f"\n{'='*75}")
            print(f"📊 Phân tích {token_name} ({chain}) - {datetime.now().strftime('%H:%M:%S')}")

            if chain == "binance" and symbol:
                df = fetch_data_binance(symbol)
            elif chain == "solana" and contract:
                df = fetch_data_solana(contract)
            else:
                df = None

            df = calculate_indicators(df)
            _, predict_msg = predict_price(df, token_name)

            await send_telegram(f"📊 *{token_name} ({chain})*\n{predict_msg}")

            buy, sell = trading_signal(df)
            if buy:
                await send_telegram(f"🚨 *TÍN HIỆU MUA MẠNH {token_name}*")
            elif sell:
                await send_telegram(f"🚨 *TÍN HIỆU BÁN {token_name}*")
            else:
                print("⏳ Không có tín hiệu rõ ràng")

            if df is not None and len(df) > 10:
                plt.figure(figsize=(12, 6))
                plt.plot(df['close'], label='Giá', linewidth=2)
                if 'MA20' in df.columns: plt.plot(df['MA20'], label='MA20', linestyle='--')
                if 'MA50' in df.columns: plt.plot(df['MA50'], label='MA50', linestyle='--')
                plt.title(f'{token_name} - {TIMEFRAME}')
                plt.legend()
                plt.grid(True)
                plt.show(block=False)
                plt.pause(2)
                plt.close()

        print("⏳ Đợi 60 giây cho vòng lặp tiếp theo...")
        await asyncio.sleep(60)

if __name__ == "__main__":
    try:
        asyncio.run(main())
    except KeyboardInterrupt:
        print("\nBot đã dừng.")
    except Exception as e:
        print(f"Lỗi nghiêm trọng: {e}")