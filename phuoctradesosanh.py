# =====================================================
# PhuocCryptoBot - Bảng so sánh giá + Volume giữa Binance, Bybit, Bitget
# ĐÃ FIX lỗi import os
# =====================================================

import ccxt
import pandas as pd
from datetime import datetime
import asyncio
import nest_asyncio
import yaml
import os
from dotenv import load_dotenv
from telegram import Bot
import warnings

warnings.filterwarnings("ignore")

nest_asyncio.apply()
load_dotenv()

# ================== CẤU HÌNH ==================
TELEGRAM_TOKEN = os.getenv("TELEGRAM_BOT_TOKEN")
TELEGRAM_CHAT_ID = os.getenv("TELEGRAM_CHAT_ID")

# Danh sách token USDT (bạn có thể thêm/xóa thoải mái)
TOKENS_LIST = [
    "BTC/USDT", "ETH/USDT", "SOL/USDT", "XRP/USDT", "BNB/USDT",
    "DOGE/USDT", "TON/USDT", "ADA/USDT", "AVAX/USDT", "SHIB/USDT",
    "PEPE/USDT", "WIF/USDT", "BONK/USDT", "SUI/USDT", "NEAR/USDT",
    "LINK/USDT", "DOT/USDT", "UNI/USDT", "ARB/USDT", "OP/USDT",
    "TRX/USDT", "BCH/USDT", "LTC/USDT", "EOS/USDT", "ETC/USDT","WLFI/USDT"
]

# Khởi tạo 3 sàn
exchanges = {
    "Binance": ccxt.binance({'enableRateLimit': True}),
    "Bybit": ccxt.bybit({'enableRateLimit': True}),
    "Bitget": ccxt.bitget({'enableRateLimit': True})
}

telegram_bot = Bot(token=TELEGRAM_TOKEN) if TELEGRAM_TOKEN and TELEGRAM_CHAT_ID else None

async def send_telegram(message: str):
    if telegram_bot and TELEGRAM_CHAT_ID:
        try:
            await telegram_bot.send_message(chat_id=TELEGRAM_CHAT_ID, text=message, parse_mode='Markdown')
        except Exception as e:
            print(f"❌ Lỗi gửi Telegram: {e}")

# ================== SO SÁNH GIÁ + VOLUME ==================
async def compare_prices():
    print(f"\n📊 Cập nhật bảng giá + Volume - {datetime.now().strftime('%H:%M:%S')}")

    rows = []
    for symbol in TOKENS_LIST:
        data = {}
        for name, ex in exchanges.items():
            try:
                ticker = ex.fetch_ticker(symbol)
                price = ticker['last']
                # Volume tính theo USDT (24h)
                volume_usdt = ticker.get('quoteVolume') or 0
                if volume_usdt == 0:
                    volume_usdt = ticker.get('baseVolume', 0) * price if price else 0
                
                data[name] = {"price": price, "volume": volume_usdt}
            except:
                data[name] = {"price": None, "volume": 0}

        # Tính chênh lệch %
        prices = [d["price"] for d in data.values() if d["price"] is not None]
        if not prices:
            continue
            
        min_p = min(prices)
        max_p = max(prices)
        diff_percent = ((max_p - min_p) / min_p * 100) if min_p > 0 else 0

        row = {
            "Token": symbol.replace("/USDT", ""),
            "Binance_Price": f"{data['Binance']['price']:.4f}" if data['Binance']['price'] else "N/A",
            "Binance_Vol": f"{data['Binance']['volume']/1_000_000:.1f}M" if data['Binance']['volume'] > 0 else "0",
            "Bybit_Price": f"{data['Bybit']['price']:.4f}" if data['Bybit']['price'] else "N/A",
            "Bybit_Vol": f"{data['Bybit']['volume']/1_000_000:.1f}M" if data['Bybit']['volume'] > 0 else "0",
            "Bitget_Price": f"{data['Bitget']['price']:.4f}" if data['Bitget']['price'] else "N/A",
            "Bitget_Vol": f"{data['Bitget']['volume']/1_000_000:.1f}M" if data['Bitget']['volume'] > 0 else "0",
            "Chênh lệch %": f"{diff_percent:.3f}%"
        }
        rows.append(row)

    df = pd.DataFrame(rows)
    
    # In bảng trong console
    print("\n" + "="*110)
    print("📋 BẢNG SO SÁNH GIÁ + VOLUME 24H (USDT)")
    print(df.to_string(index=False))
    print("="*110)

    # Gửi qua Telegram
    msg = "📋 *Bảng so sánh giá + Volume giữa 3 sàn*\n\n"
    msg += "Token | Binance Price | Vol(M) | Bybit Price | Vol(M) | Bitget Price | Vol(M) | Chênh lệch\n"
    msg += "---|---|---|---|---|---|---|---\n"
    for _, r in df.iterrows():
        msg += f"{r['Token']} | {r['Binance_Price']} | {r['Binance_Vol']} | {r['Bybit_Price']} | {r['Bybit_Vol']} | {r['Bitget_Price']} | {r['Bitget_Vol']} | {r['Chênh lệch %']}\n"

    await send_telegram(msg)

    # Cảnh báo cơ hội chênh lệch
    high_diff = df[df["Chênh lệch %"].str.replace("%", "").astype(float) > 0.3]
    if not high_diff.empty:
        opp_msg = "🚨 *Cơ hội chênh lệch > 0.3%*\n"
        for _, r in high_diff.iterrows():
            opp_msg += f"• {r['Token']}: {r['Chênh lệch %']}\n"
        await send_telegram(opp_msg)

# ================== MAIN LOOP ==================
async def main():
    await send_telegram("✅ *PhuocCryptoBot - Bảng so sánh giá đã khởi động!*\nĐang theo dõi 25 token trên Binance, Bybit, Bitget.")
    print("🚀 Bot đang chạy bảng so sánh giá + Volume...")

    while True:
        await compare_prices()
        print("⏳ Đợi 30 giây cho lần cập nhật tiếp theo...")
        await asyncio.sleep(30)

if __name__ == "__main__":
    try:
        asyncio.run(main())
    except KeyboardInterrupt:
        print("\nBot đã dừng bởi người dùng.")
    except Exception as e:
        print(f"Lỗi nghiêm trọng: {e}")