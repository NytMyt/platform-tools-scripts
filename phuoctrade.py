# =====================================================
# PhuocCryptoBot - Bot giao dịch crypto + Telegram
# File: phuoctrade.py
# =====================================================

import ccxt
import pandas as pd
from datetime import datetime
from sklearn.linear_model import LinearRegression
import matplotlib.pyplot as plt
import os
import asyncio
import nest_asyncio
from dotenv import load_dotenv

# Import Telegram (quan trọng - phải import sau khi cài thư viện)
from telegram import Bot

# Fix lỗi event loop trên Windows
nest_asyncio.apply()

load_dotenv()

# ================== CẤU HÌNH ==================
API_KEY = os.getenv("BINANCE_API_KEY")
API_SECRET = os.getenv("BINANCE_SECRET")
TELEGRAM_TOKEN = os.getenv("TELEGRAM_BOT_TOKEN")
TELEGRAM_CHAT_ID = os.getenv("TELEGRAM_CHAT_ID")

USE_REAL_MONEY = False      # Đổi True khi dùng tiền thật (rất nguy hiểm!)
TESTNET = True if not USE_REAL_MONEY else False

SYMBOLS = ["BTC/USDT", "ETH/USDT", "SOL/USDT"]
TIMEFRAME = "15m"
LIMIT = 200
INVEST_AMOUNT = 10

# Khởi tạo Exchange
exchange = ccxt.binance({
    'apiKey': API_KEY,
    'secret': API_SECRET,
    'enableRateLimit': True,
    'options': {'defaultType': 'spot'},
})

if TESTNET:
    exchange.set_sandbox_mode(True)
    print("🚀 Đang chạy ở TESTNET (Paper Trading)")

# Khởi tạo Telegram Bot
telegram_bot = None
if TELEGRAM_TOKEN and TELEGRAM_CHAT_ID:
    telegram_bot = Bot(token=TELEGRAM_TOKEN)
    print("✅ Telegram Bot đã kết nối")
else:
    print("⚠️ Cảnh báo: Telegram chưa được cấu hình đầy đủ trong file .env")

async def send_telegram(message: str):
    if not telegram_bot or not TELEGRAM_CHAT_ID:
        print("⚠️ Telegram chưa sẵn sàng")
        return
    try:
        await telegram_bot.send_message(chat_id=TELEGRAM_CHAT_ID, text=message, parse_mode='Markdown')
        print("✅ Gửi Telegram thành công")
    except Exception as e:
        print(f"❌ Lỗi gửi Telegram: {e}")

# ================== CÁC HÀM PHÂN TÍCH ==================
def fetch_data(symbol):
    ohlcv = exchange.fetch_ohlcv(symbol, TIMEFRAME, limit=LIMIT)
    df = pd.DataFrame(ohlcv, columns=['timestamp', 'open', 'high', 'low', 'close', 'volume'])
    df['timestamp'] = pd.to_datetime(df['timestamp'], unit='ms')
    return df

def calculate_indicators(df):
    df['MA20'] = df['close'].rolling(window=20).mean()
    df['MA50'] = df['close'].rolling(window=50).mean()
    delta = df['close'].diff()
    gain = (delta.where(delta > 0, 0)).rolling(window=14).mean()
    loss = (-delta.where(delta < 0, 0)).rolling(window=14).mean()
    rs = gain / loss
    df['RSI'] = 100 - (100 / (1 + rs))
    return df

def predict_price(df, symbol, steps=5):
    df['time_index'] = range(len(df))
    X = df[['time_index']]
    y = df['close']
    
    model = LinearRegression()
    model.fit(X, y)
    
    future_index = [[len(df) + i] for i in range(steps)]
    predictions = model.predict(future_index)
    
    current_price = df['close'].iloc[-1]
    msg = f"🔮 *Dự đoán {symbol}*\nGiá hiện tại: `{current_price:.2f}` USDT\n"
    for i, pred in enumerate(predictions, 1):
        trend = "📈" if pred > current_price else "📉"
        msg += f"Nến +{i}: `{pred:.2f}` {trend}\n"
    return predictions, msg

def trading_signal(df):
    last = df.iloc[-1]
    prev = df.iloc[-2]
    buy_signal = (last['MA20'] > last['MA50']) and (prev['MA20'] <= prev['MA50'])
    sell_signal = (last['MA20'] < last['MA50']) and (prev['MA20'] >= prev['MA50'])
    
    if last.get('RSI') is not None:
        if last['RSI'] > 70: sell_signal = True
        if last['RSI'] < 30: buy_signal = True
    return buy_signal, sell_signal

def place_order(symbol, side, amount_usdt):
    try:
        price = exchange.fetch_ticker(symbol)['last']
        amount = amount_usdt / price
        
        if side == 'buy':
            print(f"🧪 TEST BUY {amount:.4f} {symbol}")
            msg = f"🟢 *MUA {symbol}*\nSố lượng: `{amount:.4f}`\nGiá: `{price:.2f}` USDT"
        else:
            print(f"🧪 TEST SELL {amount:.4f} {symbol}")
            msg = f"🔴 *BÁN {symbol}*\nSố lượng: `{amount:.4f}`\nGiá: `{price:.2f}` USDT"
        
        asyncio.create_task(send_telegram(msg))
    except Exception as e:
        print(f"❌ Lỗi đặt lệnh: {e}")

# ================== MAIN LOOP ==================
async def main():
    await send_telegram("✅ *PhuocCryptoBot đã khởi động thành công!*\nĐang giám sát BTC, ETH, SOL...")
    print("🚀 Bot đang chạy... Nhấn Ctrl + C để dừng.")

    while True:
        for symbol in SYMBOLS:
            try:
                print(f"\n{'='*60}")
                print(f"📊 Phân tích {symbol} - {datetime.now().strftime('%H:%M:%S')}")
                
                df = fetch_data(symbol)
                df = calculate_indicators(df)
                
                _, predict_msg = predict_price(df, symbol)
                await send_telegram(f"📊 *{symbol} - {TIMEFRAME}*\n{predict_msg}")
                
                buy, sell = trading_signal(df)
                
                if buy:
                    print(f"🟢 TÍN HIỆU MUA {symbol}")
                    await send_telegram(f"🚨 *TÍN HIỆU MUA MẠNH {symbol}*")
                    place_order(symbol, 'buy', INVEST_AMOUNT)
                elif sell:
                    print(f"🔴 TÍN HIỆU BÁN {symbol}")
                    await send_telegram(f"🚨 *TÍN HIỆU BÁN {symbol}*")
                    place_order(symbol, 'sell', INVEST_AMOUNT)
                else:
                    print("⏳ Không có tín hiệu rõ ràng")
                
                # Vẽ biểu đồ
                plt.figure(figsize=(12, 6))
                plt.plot(df['close'], label='Giá', linewidth=2)
                plt.plot(df['MA20'], label='MA20', linestyle='--')
                plt.plot(df['MA50'], label='MA50', linestyle='--')
                plt.title(f'{symbol} - {TIMEFRAME}')
                plt.legend()
                plt.grid(True)
                plt.show(block=False)
                plt.pause(2)
                plt.close()
                
            except Exception as e:
                print(f"Lỗi với {symbol}: {e}")
                await send_telegram(f"⚠️ Lỗi {symbol}: {str(e)}")
        
        print(f"⏳ Đợi 60 giây cho nến tiếp theo...")
        await asyncio.sleep(60)

# ================== CHẠY BOT ==================
if __name__ == "__main__":
    try:
        asyncio.run(main())
    except KeyboardInterrupt:
        print("\nBot đã dừng bởi người dùng.")
    except Exception as e:
        print(f"Lỗi nghiêm trọng: {e}")