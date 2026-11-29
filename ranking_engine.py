
import math

from fundamental_engine import analyze_fundamentals
from delivery_engine import analyze_delivery
from risk_engine import analyze_risk


def combined_ranking(stock, delivery_history=None):

    result = dict(stock)

    fundamental = analyze_fundamentals(
        stock["Stock"]
    )

    # Technical Momentum: 40 marks

    technical_score = 20

    rsi = stock["RSI"]
    week = stock["Week"]
    month = stock["Month"]
    volume = stock["Volume"]

    if 55 <= rsi <= 65:
        technical_score += 8
    elif 50 <= rsi <= 70:
        technical_score += 4

    if 2 <= week <= 8:
        technical_score += 6
    elif week > 0:
        technical_score += 3

    if 3 <= month <= 15:
        technical_score += 6
    elif month > 0:
        technical_score += 3

    # Fundamental Strength: 35 marks

    fundamental_score = fundamental.get("score")

    # Volume Strength: 10 marks

    volume_score = min(
        10, round(volume / 3 * 10, 2)
    )

    # NSE Delivery Strength: 5 marks

    delivery = analyze_delivery(
        stock["Stock"],
        stock["Date"],
        delivery_history or []
    ) if stock.get("Date") else {
        "DeliveryStatus": "unavailable",
        "DeliveryScore": None,
        "DeliveryMaxScore": 5
    }

    delivery_score = delivery.get("DeliveryScore")

    # Risk Reward Strength: 10 marks

    risk = {
        "RiskStatus": "unavailable",
        "RiskScore": None,
        "RiskMaxScore": 10
    }

    if (
        fundamental.get("qualified", False)
        and delivery.get("DeliveryStatus") == "complete"
        and stock.get("Date")
    ):

        risk = analyze_risk(
            stock["Stock"],
            trade_date=stock["Date"],
            capital=200000,
            risk_per_trade=0.5
        )

    risk_score = risk.get("RiskScore")

    risk_qualified = (
        risk.get("RiskStatus") == "complete"
        and risk.get("RiskDate") == stock.get("Date")
        and risk_score is not None
        and risk.get("RiskPercent", 100) <= 7
        and risk.get("SuggestedQuantity", 0) > 0
        and risk.get("TradeSetup") == "BREAKOUT WATCHLIST"
    )

    # Combined Score: 100 marks

    total_score = None

    if fundamental_score is not None:

        total_score = round(
            technical_score
            + fundamental_score
            + volume_score
            + (
                delivery_score
                if delivery_score is not None
                else 0
            )
            + (
                risk_score
                if risk_score is not None
                else 0
            ),
            2
        )

    available_marks = (
        50
        + fundamental.get("available_marks", 0)
        + (5 if delivery_score is not None else 0)
        + (10 if risk_score is not None else 0)
    )

    result.update(delivery)
    result.update(risk)

    result.update({

        "TechnicalScore": technical_score,
        "FundamentalScore": fundamental_score,
        "VolumeScore": volume_score,
        "DeliveryScore": delivery_score,
        "RiskScore": risk_score,

        "CombinedScore": total_score,
        "MaxScore": 100,
        "ImplementedMaxScore": 100,
        "AvailableMarks": available_marks,

        "FundamentalStatus": fundamental.get(
            "status"
        ),

        "FundamentalQualified": fundamental.get(
            "qualified", False
        ),

        "DeliveryQualified": (
            delivery.get("DeliveryStatus")
            == "complete"
            and delivery_score is not None
            and delivery.get("DeliveryDate")
            == stock.get("Date")
        ),

        "RiskQualified": risk_qualified,

        "MarketCap": fundamental.get(
            "market_cap_cr"
        ),

        "PE": fundamental.get("pe"),
        "ROCE": fundamental.get("roce"),
        "ROE": fundamental.get("roe"),

        "DebtEquity": fundamental.get(
            "debt_equity"
        ),

        "PEG": fundamental.get("peg"),

        "SalesGrowth": fundamental.get(
            "sales_growth"
        ),

        "ProfitGrowth": fundamental.get(
            "profit_growth"
        ),

        "Sector": fundamental.get("sector"),

        "MissingData": fundamental.get(
            "missing", []
        ),

        "FailedRules": fundamental.get(
            "failed", []
        )

    })

    return result


def rank_stocks(stocks, delivery_history=None):

    ranked = []
    review = []

    for stock in stocks:

        try:

            result = combined_ranking(
                stock,
                delivery_history
            )

            if (
                result["FundamentalQualified"]
                and result["DeliveryQualified"]
                and result["RiskQualified"]
                and result["AvailableMarks"] == 100
                and result["CombinedScore"] is not None
            ):

                ranked.append(result)

            else:

                review.append(result)

        except Exception as error:

            review.append({

                **stock,
                "RankingStatus": "error",
                "Error": type(error).__name__

            })

    ranked.sort(

        key=lambda x: (
            x["CombinedScore"],
            x["RiskScore"],
            x["DeliveryScore"],
            x["VolumeScore"]
        ),

        reverse=True

    )

    for rank, stock in enumerate(ranked, 1):

        stock["Rank"] = rank

    return ranked, review
