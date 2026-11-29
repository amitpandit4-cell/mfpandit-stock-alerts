
import math
import pandas as pd
import yfinance as yf

from ta.volatility import AverageTrueRange


def analyze_risk(
    symbol,
    trade_date=None,
    capital=200000,
    risk_per_trade=0.5
):

    result = {
        "RiskStatus": "unavailable",
        "RiskScore": None,
        "RiskMaxScore": 10
    }

    try:

        stock = yf.Ticker(symbol)

        df = stock.history(
            period="2y",
            auto_adjust=False
        )

        if trade_date is not None:

            cutoff = pd.Timestamp(trade_date).date()

            df = df[df.index.date <= cutoff]

        df = df.dropna(
            subset=["High", "Low", "Close"]
        )

        if len(df) < 253:
            return result

        latest_date = str(df.index[-1].date())

        if trade_date is not None:
            if latest_date != str(trade_date):
                return result

        price = float(df["Close"].iloc[-1])

        atr = float(
            AverageTrueRange(
                high=df["High"],
                low=df["Low"],
                close=df["Close"],
                window=14
            ).average_true_range().iloc[-1]
        )

        high52 = float(
            df["High"].tail(252).max()
        )

        low52 = float(
            df["Low"].tail(252).min()
        )

        breakout = float(
            df["High"].tail(20).max()
        )

        support = float(
            df["Low"].tail(10).min()
        )

        if not all(
            math.isfinite(v) and v > 0
            for v in [
                price, atr, high52,
                low52, breakout, support
            ]
        ):
            return result

        # Breakout Entry

        entry = math.ceil(
            breakout * 1.001 * 100
        ) / 100

        # ATR and Support Stop Loss

        stop_loss = math.floor(
            min(
                entry - 1.5 * atr,
                support
            ) * 100
        ) / 100

        risk = entry - stop_loss

        if risk <= 0 or stop_loss <= 0:
            return result

        risk_percent = risk / entry * 100

        # Risk Reward Targets

        target1 = round(
            entry + 2 * risk, 2
        )

        target2 = round(
            entry + 3 * risk, 2
        )

        upside1 = (
            (target1 / entry - 1) * 100
        )

        upside2 = (
            (target2 / entry - 1) * 100
        )

        atr_percent = atr / price * 100

        entry_distance = (
            (entry / price - 1) * 100
        )

        high_distance = (
            (high52 - price) / high52 * 100
        )

        year_return = (
            price /
            float(df["Close"].iloc[-253])
            - 1
        ) * 100

        # Position Sizing

        risk_amount = (
            capital * risk_per_trade / 100
        )

        quantity = min(
            int(risk_amount / risk),
            int(capital / entry)
        )

        investment = quantity * entry

        # Risk Scoring: 10 Marks

        score = 0

        if risk_percent <= 3:
            score += 4

        elif risk_percent <= 5:
            score += 3

        elif risk_percent <= 7:
            score += 1

        if 0 <= entry_distance <= 2:
            score += 2

        elif 0 <= entry_distance <= 4:
            score += 1

        if 0 <= high_distance <= 5:
            score += 2

        elif 0 <= high_distance <= 10:
            score += 1

        if 0 < atr_percent <= 3:
            score += 2

        elif atr_percent <= 5:
            score += 1

        # Trade Setup Status

        if risk_percent > 7:

            setup = "HIGH RISK - AVOID"

        elif quantity <= 0:

            setup = "POSITION SIZE TOO SMALL"

        elif entry_distance > 4:

            setup = "WAIT FOR BREAKOUT"

        else:

            setup = "BREAKOUT WATCHLIST"

        result.update({

            "RiskStatus": "complete",

            "RiskDate": latest_date,

            "EntryPrice": round(entry, 2),

            "StopLoss": round(stop_loss, 2),

            "Target1": target1,

            "Target2": target2,

            "RiskPerShare": round(risk, 2),

            "RiskPercent": round(
                risk_percent, 2
            ),

            "Target1Upside": round(
                upside1, 2
            ),

            "Target2Upside": round(
                upside2, 2
            ),

            "RiskReward1": "1:2",

            "RiskReward2": "1:3",

            "ATR": round(atr, 2),

            "ATRPercent": round(
                atr_percent, 2
            ),

            "Support": round(support, 2),

            "Resistance": round(
                breakout, 2
            ),

            "High52Week": round(high52, 2),

            "Low52Week": round(low52, 2),

            "DistanceFrom52High": round(
                high_distance, 2
            ),

            "EntryDistance": round(
                entry_distance, 2
            ),

            "OneYearReturn": round(
                year_return, 2
            ),

            "Capital": capital,

            "RiskBudget": round(
                risk_amount, 2
            ),

            "SuggestedQuantity": quantity,

            "InvestmentAmount": round(
                investment, 2
            ),

            "EstimatedLoss": round(
                quantity * risk, 2
            ),

            "EstimatedProfitT1": round(
                quantity * (target1 - entry), 2
            ),

            "EstimatedProfitT2": round(
                quantity * (target2 - entry), 2
            ),

            "TradeSetup": setup,

            "RiskScore": score

        })

        return result

    except Exception as error:

        print(
            "Risk Engine Error:",
            symbol,
            type(error).__name__
        )

        result["RiskStatus"] = "error"

        return result


if __name__ == "__main__":

    import json

    print("MF PANDIT PRO V6")
    print("RISK REWARD ENGINE TEST")
    print("=" * 50)

    for symbol in [
        "HAL.NS",
        "LODHA.NS",
        "RELIANCE.NS"
    ]:

        print("\nAnalyzing:", symbol)

        result = analyze_risk(symbol)

        print(
            json.dumps(
                result,
                indent=2
            )
        )

        print("-" * 50)

    print("RISK ENGINE TEST COMPLETED")
