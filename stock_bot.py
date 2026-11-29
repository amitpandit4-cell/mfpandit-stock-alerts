
import os
import json
import math
import pandas as pd
import yfinance as yf
import requests

from pathlib import Path
from datetime import datetime
from zoneinfo import ZoneInfo
from ta.momentum import RSIIndicator
from ta.trend import MACD
from dotenv import load_dotenv

from stock_universe import get_stock_universe
from ranking_engine import rank_stocks
from delivery_engine import get_delivery_history
from risk_engine import analyze_risk
load_dotenv()

BOT_TOKEN = os.getenv("TELEGRAM_BOT_TOKEN")
CHAT_ID = os.getenv("TELEGRAM_CHAT_ID")

STOCKS = get_stock_universe("NIFTY500")

print(f"MF PANDIT PRO V6: {len(STOCKS)} stocks loaded")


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

    if not math.isfinite(avg_volume) or avg_volume <= 0:
        raise ValueError("Invalid volume data")

    volume_ratio = float(volume.iloc[-1] / avg_volume)

    week_return = float(
        (price / close.iloc[-6] - 1) * 100
    )

    month_return = float(
        (price / close.iloc[-21] - 1) * 100
    )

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
        "Month": round(month_return, 2),
        "DMA50": round(float(dma50.iloc[-1]), 2),
        "DMA200": round(float(dma200.iloc[-1]), 2),
        "TradedVolume": int(volume.iloc[-1])
    }


def send_telegram(message):

    if not BOT_TOKEN or not CHAT_ID:
        raise RuntimeError("Telegram not configured")

    try:
        response = requests.post(
            f"https://api.telegram.org/bot{BOT_TOKEN}/sendMessage",
            json={
                "chat_id": CHAT_ID,
                "text": message
            },
            timeout=30
        )

        print("Telegram status:", response.status_code)

        if response.status_code != 200:
            raise RuntimeError("Telegram delivery failed")

        if not response.json().get("ok"):
            raise RuntimeError("Telegram rejected message")

    except requests.RequestException:
        raise RuntimeError("Telegram connection failed") from None


def main():

    results = []
    failed = []

    print("MF PANDIT PRO V6 STOCK SCAN STARTED")

    if not STOCKS:
        raise RuntimeError("Stock universe is empty")

    for symbol in STOCKS:

        try:

            print("Scanning:", symbol)

            result = scan_stock(symbol)

            if result:
                results.append(result)

        except Exception as error:

            failed.append(symbol)

            print(
                "Data error:",
                symbol,
                type(error).__name__
            )

    print("Technical Qualified:", len(results))

    
    # NSE Delivery History

    today = datetime.now(
        ZoneInfo("Asia/Kolkata")
    ).date()

    delivery_history = get_delivery_history(today)

    print("NSE Reports Loaded:", len(delivery_history))

    latest_delivery_date = (
        delivery_history[0][0].isoformat()
        if delivery_history else None
    )

    print("Latest Delivery Date:", latest_delivery_date)

    # Combined Ranking Engine V5

    ranked, review = rank_stocks(
        results,
        delivery_history
    )

    validated = []

    for stock in ranked:

        if (
            stock.get("DeliveryStatus") == "complete"
            and stock.get("DeliveryScore") is not None
            and stock.get("DeliveryDate") == stock.get("Date")
            and stock.get("Date") == latest_delivery_date
        ):
            validated.append(stock)

        else:
            stock["ReviewReason"] = (
                "Delivery data incomplete or date mismatch"
            )
            review.append(stock)

    risk_validated = []

    for stock in validated:

        risk = analyze_risk(
            stock["Stock"],
            stock["Date"]
        )

        stock.update(risk)

        if (
            risk.get("RiskStatus") == "complete"
            and risk.get("RiskScore") is not None
            and risk.get("RiskDate") == stock.get("Date")
            and risk.get("RiskPercent", 100) <= 7
            and risk.get("SuggestedQuantity", 0) > 0
        ):

            stock["CombinedScore"] = round(
                stock["TechnicalScore"]
                + stock["FundamentalScore"]
                + stock["VolumeScore"]
                + stock["DeliveryScore"]
                + stock["RiskScore"],
                2
            )

            stock["ImplementedMaxScore"] = 100
            stock["MaxScore"] = 100
            stock["AvailableMarks"] += 10

            risk_validated.append(stock)

        else:

            stock["ReviewReason"] = (
                "Risk data incomplete or high risk"
            )

            review.append(stock)

    ranked = sorted(
        risk_validated,
        key=lambda x: (
            x["CombinedScore"],
            x["RiskScore"],
            x["DeliveryScore"],
            x["VolumeScore"]
        ),
        reverse=True
    )

    for i, stock in enumerate(ranked, 1):
        stock["Rank"] = i

    top_stocks = ranked[:5]


    fundamental_errors = [
        stock["Stock"]
        for stock in review
        if stock.get("FundamentalStatus") == "error"
    ]

    print("Fundamental Qualified:", len(ranked))
    print("Review Stocks:", len(review))

    message = "MF PANDIT PRO V6\n"
    message += "COMBINED STOCK RANKING\n"
    message += "NIFTY 500 Swing Trading Watchlist\n\n"

    message += f"Total Stocks: {len(STOCKS)}\n"
    message += f"Technical Qualified: {len(results)}\n"
    message += f"Combined Qualified: {len(ranked)}\n"
    message += f"Review Stocks: {len(review)}\n\n"

    for i, stock in enumerate(top_stocks, 1):

        message += (
            f"{i}. {stock['Stock']}\n"
            f"Date: {stock['Date']}\n"
            f"CMP: Rs. {stock['Price']}\n"
            f"Score: {stock['CombinedScore']}/100\n"
            f"Technical: {stock['TechnicalScore']}/40\n"
            f"Fundamental: {stock['FundamentalScore']}/35\n"
            f"Volume Score: {stock['VolumeScore']}/10\n"
            f"Delivery Score: {stock['DeliveryScore']}/5\n"
            
            f"Risk Score: {stock['RiskScore']}/10\n"
            f"\nTRADE SETUP\n"
            f"Entry: Rs. {stock['EntryPrice']}\n"
            f"Stop Loss: Rs. {stock['StopLoss']}\n"
            f"Target 1: Rs. {stock['Target1']} (1:2)\n"
            f"Target 2: Rs. {stock['Target2']} (1:3)\n"
            f"Risk: {stock['RiskPercent']}%\n"
            f"Target 1 Upside: {stock['Target1Upside']}%\n"
            f"Target 2 Upside: {stock['Target2Upside']}%\n"
            f"Quantity: {stock['SuggestedQuantity']}\n"
            f"Investment: Rs. {stock['InvestmentAmount']}\n"
            f"Estimated Loss: Rs. {stock['EstimatedLoss']}\n"
            f"1 Year Return: {stock['OneYearReturn']}%\n"
            f"Setup: {stock['TradeSetup']}\n\n"

            f"Delivery %: {stock['DeliveryPercent']}%\n"
            f"Delivery 5D Ratio: {stock['DeliveryRatio5D']}x\n"
            f"Delivery 20D Ratio: {stock['DeliveryRatio20D']}x\n"
            f"RSI: {stock['RSI']}\n"
            f"Volume: {stock['Volume']}x\n"
            f"PE: {stock['PE']}\n"
            f"ROCE: {stock['ROCE']}%\n"
            f"ROE: {stock['ROE']}%\n"
            f"Debt/Equity: {stock['DebtEquity']}\n"
            f"PEG: {stock['PEG']}\n"
            f"Sales Growth: {stock['SalesGrowth']}%\n"
            f"Profit Growth: {stock['ProfitGrowth']}%\n"
            f"1 Week: {stock['Week']}%\n"
            f"1 Month: {stock['Month']}%\n\n"
        )

    if not top_stocks:

        message += (
            "No fully qualifying stocks found "
            "in available data.\n\n"
        )

    message += f"Technical Data Errors: {len(failed)}\n"
    message += f"Fundamental Errors: {len(fundamental_errors)}\n"

    message += "\nRisk Reward Engine: V6 Enabled.\n"
    message += "Research watchlist only."

    # Dashboard Report

    report = {

        "system": "MF PANDIT PRO V6",

        "strategy": "Technical + Fundamental + Volume + Delivery + Risk Reward",

        "last_scan": datetime.now(
            ZoneInfo("Asia/Kolkata")
        ).isoformat(timespec="seconds"),

        "total_stocks": len(STOCKS),

        "successful_scans": len(STOCKS) - len(failed),

        "technical_qualified": len(results),

        
        "fundamental_qualified": sum(
            1 for stock in ranked + review
            if stock.get("FundamentalQualified") is True
        ),
        "qualified_stocks": len(ranked),

        "selected_stocks": len(top_stocks),

        "review_count": len(review),

        "implemented_max_score": 100,

        "max_score": 100,

        "status": (
            "data_unavailable"
            if len(failed) == len(STOCKS)
            else "partial"
            if failed or fundamental_errors or any(
                stock.get("FundamentalStatus") == "partial"
                or stock.get("DeliveryStatus") in (
                    "unavailable", "partial", "error"
                )
                or stock.get("RiskStatus") in (
                    "unavailable", "partial", "error"
                )
                for stock in review
            )
            else "completed"
        ),

        "data_errors": failed,

        "fundamental_errors": fundamental_errors,

        "stocks": top_stocks,

        "review_stocks": review
    }

    report_path = Path("docs/report.json")

    report_path.parent.mkdir(
        parents=True,
        exist_ok=True
    )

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
