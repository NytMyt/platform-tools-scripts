# =====================================================
# PhuocCryptoBot - So sánh giá + Volume (Binance, Bybit, Bitget, OKX)
# Telegram: Bảng đẹp, cảnh báo chênh lệch, top volume
# =====================================================

import ccxt
import pandas as pd
from datetime import datetime
import asyncio
import nest_asyncio
import os
from dotenv import load_dotenv
from telegram import Bot
import warnings

warnings.filterwarnings("ignore")
nest_asyncio.apply()
load_dotenv()

# =====================================================
# CẤU HÌNH
# =====================================================

TELEGRAM_TOKEN   = os.getenv("TELEGRAM_BOT_TOKEN")
TELEGRAM_CHAT_ID = os.getenv("TELEGRAM_CHAT_ID")

# Khoảng thời gian cập nhật (giây)
UPDATE_INTERVAL = 30

# Ngưỡng cảnh báo chênh lệch (%)
ALERT_THRESHOLD = 0.3

# Danh sách token theo dõi
TOKENS_LIST = [
    "BTC/USDT",  "ETH/USDT",  "SOL/USDT",  "XRP/USDT",  "BNB/USDT",
    "DOGE/USDT", "TON/USDT",  "ADA/USDT",  "AVAX/USDT", "SHIB/USDT",
    "PEPE/USDT", "WIF/USDT",  "BONK/USDT", "SUI/USDT",  "NEAR/USDT",
    "LINK/USDT", "DOT/USDT",  "UNI/USDT",  "ARB/USDT",  "OP/USDT",
    "TRX/USDT",  "BCH/USDT",  "LTC/USDT",  "EOS/USDT",  "ETC/USDT","RAVE/USDT",
    "IMX/USDT",
]

# =====================================================
# KHỞI TẠO SÀN & TELEGRAM
# =====================================================

exchanges = {
    "Binance": ccxt.binance({'enableRateLimit': True}),
    "Bybit":   ccxt.bybit({'enableRateLimit': True}),
    "Bitget":  ccxt.bitget({'enableRateLimit': True}),
    "OKX":     ccxt.okx({'enableRateLimit': True}),
}

telegram_bot = Bot(token=TELEGRAM_TOKEN) if TELEGRAM_TOKEN and TELEGRAM_CHAT_ID else None


# =====================================================
# HELPER: GỬI TELEGRAM
# =====================================================

async def send_telegram(message: str):
    """Gửi tin nhắn Telegram với parse_mode HTML."""
    if not (telegram_bot and TELEGRAM_CHAT_ID):
        return
    try:
        await telegram_bot.send_message(
            chat_id=TELEGRAM_CHAT_ID,
            text=message,
            parse_mode="HTML",
        )
    except Exception as e:
        print(f"❌ Lỗi gửi Telegram: {e}")


# =====================================================
# HELPER: FORMAT DỮ LIỆU
# =====================================================

def fmt_price(price: float | None) -> str:
    """Tự động chọn số chữ số thập phân phù hợp với giá trị."""
    if price is None:
        return "N/A"
    if price >= 10_000:
        return f"{price:,.1f}"
    if price >= 1_000:
        return f"{price:,.2f}"
    if price >= 1:
        return f"{price:.4f}"
    if price >= 0.0001:
        return f"{price:.6f}"
    return f"{price:.9f}"


def fmt_vol(vol_usdt: float) -> str:
    """Hiển thị volume dạng 1.2B / 845M / 12K."""
    if vol_usdt >= 1_000_000_000:
        return f"{vol_usdt / 1_000_000_000:.1f}B"
    if vol_usdt >= 1_000_000:
        return f"{vol_usdt / 1_000_000:.0f}M"
    if vol_usdt >= 1_000:
        return f"{vol_usdt / 1_000:.0f}K"
    return "—"


def diff_tag(diff: float) -> str:
    """Emoji + nhãn mức chênh lệch."""
    if diff > 0.5:
        return "🔴"
    if diff > 0.3:
        return "🟠"
    if diff > 0.1:
        return "🟡"
    return "🟢"


# =====================================================
# FORMAT: TÓM TẮT NHANH
# =====================================================

def msg_summary(rows: list[dict]) -> str:
    """
    Tin nhắn 1 — Tóm tắt toàn bộ batch:
    đếm token theo mức chênh lệch + token có cơ hội tốt nhất.
    """
    now    = datetime.now().strftime("%d/%m/%Y %H:%M:%S")
    high   = sum(1 for r in rows if r["diff"] > 0.3)
    medium = sum(1 for r in rows if 0.1 < r["diff"] <= 0.3)
    low    = sum(1 for r in rows if r["diff"] <= 0.1)
    best   = max(rows, key=lambda x: x["diff"])

    return (
        f"📊 <b>PHUOC CRYPTO BOT</b>\n"
        f"🕐 <code>{now}</code>\n"
        f"━━━━━━━━━━━━━━━━━━\n"
        f"🔴 Chênh lệch cao (&gt;0.3%) : <b>{high}</b> token\n"
        f"🟡 Trung bình (0.1–0.3%)   : <b>{medium}</b> token\n"
        f"🟢 Thấp (&lt;0.1%)          : <b>{low}</b> token\n"
        f"━━━━━━━━━━━━━━━━━━\n"
        f"🏆 Cơ hội tốt nhất: <b>{best['token']}</b> "
        f"<code>{best['diff']:.3f}%</code>"
    )


# =====================================================
# FORMAT: BẢNG GIÁ TỔNG QUAN
# =====================================================

def msg_price_table(rows: list[dict]) -> str:
    """
    Tin nhắn 2 — Bảng giá monospace, 1 dòng/token.
    Cột: Token | Binance | Bybit | Bitget | OKX | ±%
    """
    header = (
        f"📋 <b>BẢNG SO SÁNH GIÁ</b>\n"
        f"<code>"
        f"{'Token':<6} {'Binance':>11} {'Bybit':>11} {'Bitget':>11} {'OKX':>11} {'±%':>7}\n"
        f"{'─'*57}\n"
    )
    body = ""
    for r in rows:
        diff_str = f"{r['diff']:.3f}%"
        tag      = diff_tag(r["diff"])
        body += (
            f"{r['token']:<6}"
            f" {r['binance_price']:>11}"
            f" {r['bybit_price']:>11}"
            f" {r['bitget_price']:>11}"
            f" {r['okx_price']:>11}"
            f" {diff_str:>6} {tag}\n"
        )
    return header + body + "</code>"


# =====================================================
# FORMAT: CẢNH BÁO CƠ HỘI CHÊNH LỆCH
# =====================================================

def msg_opportunity_alert(rows: list[dict]) -> str:
    """
    Tin nhắn 3 — Chi tiết từng token có chênh lệch > ALERT_THRESHOLD.
    Hiển thị giá + volume từng sàn, gợi ý sàn mua/bán.
    Trả về chuỗi rỗng nếu không có cơ hội.
    """
    alerts = [r for r in rows if r["diff"] > ALERT_THRESHOLD]
    if not alerts:
        return ""

    # Sắp xếp từ cao xuống thấp
    alerts.sort(key=lambda x: x["diff"], reverse=True)

    lines = [f"🚨 <b>CƠ HỘI CHÊNH LỆCH &gt; {ALERT_THRESHOLD}%</b>\n"]
    for r in alerts:
        tag = diff_tag(r["diff"])
        lines.append(
            f"{tag} <b>{r['token']}</b>  "
            f"<code>{r['diff']:.3f}%</code>\n"
            f"  Binance  <code>{r['binance_price']:>12}</code>  <i>Vol: {r['binance_vol']}</i>\n"
            f"  Bybit    <code>{r['bybit_price']:>12}</code>  <i>Vol: {r['bybit_vol']}</i>\n"
            f"  Bitget   <code>{r['bitget_price']:>12}</code>  <i>Vol: {r['bitget_vol']}</i>\n"
            f"  OKX      <code>{r['okx_price']:>12}</code>  <i>Vol: {r['okx_vol']}</i>\n"
            f"  ✅ Mua: <b>{r['buy_at']}</b>  →  Bán: <b>{r['sell_at']}</b>\n"
        )
    return "\n".join(lines)


# =====================================================
# FORMAT: TOP VOLUME
# =====================================================

def msg_volume_leaders(rows: list[dict]) -> str:
    """
    Tin nhắn 4 — Top 5 token volume 24h cao nhất (theo Binance).
    """
    top5 = sorted(rows, key=lambda x: x["binance_vol_raw"], reverse=True)[:5]
    medals = ["🥇", "🥈", "🥉", "4️⃣", "5️⃣"]

    lines = ["💧 <b>TOP 5 VOLUME BINANCE 24H</b>\n"]
    for i, r in enumerate(top5):
        lines.append(
            f"  {medals[i]} <b>{r['token']}</b>  "
            f"<code>{r['binance_vol']}</code>"
        )
    return "\n".join(lines)


# =====================================================
# FETCH DỮ LIỆU & BUILD ROWS
# =====================================================

def fetch_ticker_safe(exchange, symbol: str) -> dict:
    """Fetch ticker, trả về dict rỗng nếu lỗi."""
    try:
        ticker      = exchange.fetch_ticker(symbol)
        price       = ticker.get("last")
        vol_usdt    = ticker.get("quoteVolume") or 0
        if vol_usdt == 0 and price:
            vol_usdt = ticker.get("baseVolume", 0) * price
        return {"price": price, "volume": vol_usdt}
    except Exception:
        return {"price": None, "volume": 0}


def build_row(symbol: str, data: dict) -> dict | None:
    """Tính toán chênh lệch và trả về 1 row chuẩn hóa."""
    ex_names = list(exchanges.keys())
    prices   = {name: data[name]["price"] for name in ex_names if data[name]["price"]}
    if not prices:
        return None

    min_p   = min(prices.values())
    max_p   = max(prices.values())
    diff    = ((max_p - min_p) / min_p * 100) if min_p > 0 else 0
    buy_at  = min(prices, key=prices.get)
    sell_at = max(prices, key=prices.get)
    token   = symbol.replace("/USDT", "")

    return {
        "token":           token,
        "diff":            diff,
        "buy_at":          buy_at,
        "sell_at":         sell_at,
        # Giá đã format
        "binance_price":   fmt_price(data["Binance"]["price"]),
        "bybit_price":     fmt_price(data["Bybit"]["price"]),
        "bitget_price":    fmt_price(data["Bitget"]["price"]),
        "okx_price":       fmt_price(data["OKX"]["price"]),
        # Volume đã format
        "binance_vol":     fmt_vol(data["Binance"]["volume"]),
        "bybit_vol":       fmt_vol(data["Bybit"]["volume"]),
        "bitget_vol":      fmt_vol(data["Bitget"]["volume"]),
        "okx_vol":         fmt_vol(data["OKX"]["volume"]),
        # Volume raw để sort
        "binance_vol_raw": data["Binance"]["volume"],
    }


# =====================================================
# MAIN: SO SÁNH GIÁ
# =====================================================

async def compare_prices():
    print(f"\n📊 Đang cập nhật — {datetime.now().strftime('%H:%M:%S')}")

    rows = []
    for symbol in TOKENS_LIST:
        data = {name: fetch_ticker_safe(ex, symbol) for name, ex in exchanges.items()}
        row  = build_row(symbol, data)
        if row:
            rows.append(row)

    if not rows:
        print("⚠️  Không lấy được dữ liệu nào.")
        return

    # ── In console ──────────────────────────────────
    df = pd.DataFrame(rows)[
        ["token", "binance_price", "bybit_price", "bitget_price", "okx_price", "diff"]
    ]
    df["diff"] = df["diff"].map(lambda x: f"{x:.3f}%")
    print("\n" + "=" * 90)
    print("  BẢNG SO SÁNH GIÁ 4 SÀN")
    print(df.to_string(index=False))
    print("=" * 90)

    # ── Gửi Telegram: 4 tin nhắn ────────────────────
    await send_telegram(msg_summary(rows))
    await send_telegram(msg_price_table(rows))

    opp = msg_opportunity_alert(rows)
    if opp:
        await send_telegram(opp)
    else:
        print("ℹ️  Không có cơ hội chênh lệch > 0.3%")

    await send_telegram(msg_volume_leaders(rows))


# =====================================================
# ENTRY POINT
# =====================================================

async def main():
    startup_msg = (
        "✅ <b>PhuocCryptoBot đã khởi động</b>\n"
        f"📡 Theo dõi <b>{len(TOKENS_LIST)}</b> token trên 4 sàn\n"
        f"⏱ Cập nhật mỗi <b>{UPDATE_INTERVAL}s</b>\n"
        f"🚨 Cảnh báo khi chênh lệch &gt; <b>{ALERT_THRESHOLD}%</b>"
    )
    await send_telegram(startup_msg)
    print(f"🚀 Bot đang chạy — {len(TOKENS_LIST)} token, 4 sàn, mỗi {UPDATE_INTERVAL}s")

    while True:
        await compare_prices()
        print(f"⏳ Đợi {UPDATE_INTERVAL}s...")
        await asyncio.sleep(UPDATE_INTERVAL)


if __name__ == "__main__":
    try:
        asyncio.run(main())
    except KeyboardInterrupt:
        print("\n⛔ Bot đã dừng.")
    except Exception as e:
        print(f"💥 Lỗi nghiêm trọng: {e}")