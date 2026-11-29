import os
import pandas as pd
import yfinance as yf
import requests
from ta.momentum import RSIIndicator
from ta.trend import MACD
from dotenv import load_dotenv

load_dotenv()

BOT_TOKEN = os.getenv("TELEGRAM_BOT_TOKEN")
CHAT_ID = os.getenv("TELEGRAM_CHAT_ID")

STOCKS = [
    "RELIANCE.NS", "TCS.NS", "INFY.NS",
    "HDFCBANK.NS", "ICICIBANK.NS",
    "SBIN.NS", "LT.NS", "COFORGE.NS",
    "HEROMOTOCO.NS", "GLENMARK.NS",
    "ENGINERSIN.NS", "CHENNPETRO.NS",
    "EMCURE.NS", "SHRINGARMS.NS"
]

def scan_stock(symbol):
    stock = yf.Ticker(symbol)
    df = stock.history(period="1y", auto_adjust=False)

    if len(df) < 201:
        raise ValueError("Insufficient price history")

    close = df["Close"]
    volume = df["Volume"]

    price = float(close.iloc[-1])
    dma50 = close.rolling(50).mean()
    dma200 = close.rolling(200).mean()

    rsi = float(RSIIndicator(close).rsi().iloc[-1])
    macd = MACD(close)

    avg_volume = volume.shift(1).rolling(20).mean().iloc[-1]

    if avg_volume <= 0:
        return None

    volume_ratio = float(volume.iloc[-1] / avg_volume)
    week_return = float((price / close.iloc[-6] - 1) * 100)
    month_return = float((price / close.iloc[-21] - 1) * 100)

    conditions = [
        price > 50,
        price > dma50.iloc[-1],
        price > dma200.iloc[-1],
        dma50.iloc[-1] > dma50.iloc[-2],
        50 <= rsi <= 70,
        macd.macd().iloc[-1] > macd.macd_signal().iloc[-1],
        volume_ratio > 1.5,
        volume.iloc[-1] > 100000,
        week_return > 0,
        month_return > 0
    ]

    if not all(conditions):
        return None

    return {
        "Stock": symbol,
        "Date": str(df.index[-1].date()),
        "Price": round(price, 2),
        "RSI": round(rsi, 2),
        "Volume": round(volume_ratio, 2),
        "Week": round(week_return, 2),
        "Month": round(month_return, 2)
    }

def send_telegram(message):
    if not BOT_TOKEN or not CHAT_ID:
        print("Telegram not configured yet.")
        return

    try:
        response = requests.post(
            f"https://api.telegram.org/bot{BOT_TOKEN}/sendMessage",
            json={"chat_id": CHAT_ID, "text": message},
            timeout=30
        )
        print("Telegram status:", response.status_code)
    except requests.RequestException:
        print("Telegram connection failed.")

def main():
    results = []
    failed = []

    print("MF PANDIT STOCK SCAN STARTED")

    for symbol in STOCKS:
        try:
            print("Scanning:", symbol)
            result = scan_stock(symbol)
            if result:
                results.append(result)
        except Exception:
            failed.append(symbol)
            print("Data error:", symbol)

    results.sort(
        key=lambda x: (x["Volume"], x["Month"]),
        reverse=True
    )

    message = "MF PANDIT STOCK ALERT\n"
    message += "Technical Momentum Watchlist\n\n"

    for i, stock in enumerate(results[:5], 1):
        message += (
            f"{i}. {stock['Stock']}\n"
            f"Date: {stock['Date']}\n"
            f"Price: Rs. {stock['Price']}\n"
            f"RSI: {stock['RSI']}\n"
            f"Volume: {stock['Volume']}x\n"
            f"1 Week: {stock['Week']}%\n"
            f"1 Month: {stock['Month']}%\n\n"
        )

    if not results:
        message += "No qualifying stocks found in available data.\n"

    if failed:
        message += "\nData errors: " + ", ".join(failed)

    message += "\nResearch watchlist only."

    
    # MF PANDIT Dashboard Report Integration
    import json
    from pathlib import Path
    from datetime import datetime
    from zoneinfo import ZoneInfo

    report = {
        "system": "MF PANDIT PRO",
        "strategy": "Technical Momentum",
        "last_scan": datetime.now(
            ZoneInfo("Asia/Kolkata")
        ).isoformat(timespec="seconds"),
        "total_stocks": len(STOCKS),
        "successful_scans": len(STOCKS) - len(failed),
        "qualified_stocks": len(results),
        "selected_stocks": len(results[:5]),
        "status": (
            "data_unavailable" if len(failed) == len(STOCKS)
            else "partial" if failed
            else "completed"
        ),
        "data_errors": failed,
        "stocks": [
            {"Rank": i, **stock}
            for i, stock in enumerate(results[:5], 1)
        ]
    }

    report_path = Path("docs/report.json")
    report_path.parent.mkdir(parents=True, exist_ok=True)

    with report_path.open("w", encoding="utf-8") as f:
        json.dump(
            report,
            f,
            indent=4,
            ensure_ascii=False,
            default=str
        )

    print("Dashboard report generated successfully")

    print(message)
    send_telegram(message)

if __name__ == "__main__":
    main()





if __name__ == "__main__":
    main()


if __name__ == "__main__":
    main()


if __name__ == "__main__":
    main()

