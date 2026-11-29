
import math
from fundamental_engine import analyze_fundamentals


def combined_ranking(stock):

    result = dict(stock)

    fundamental = analyze_fundamentals(
        stock["Stock"]
    )

    technical_score = 0

    # Technical Momentum: 40 marks
    # Existing scanner confirms all technical rules
    technical_score += 20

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

    # Traded Volume Strength: 10 marks
    volume_score = min(
        10, round(volume / 3 * 10, 2)
    )

    # Delivery Strength: 5 marks
    # Pending verified NSE delivery data
    delivery_score = None

    # Risk Reward: 10 marks
    # Pending validated entry and stop loss
    risk_score = None

    total_score = None

    if fundamental_score is not None:
        total_score = round(
            technical_score
            + fundamental_score
            + volume_score,
            2
        )

    result.update({

        "TechnicalScore": technical_score,
        "FundamentalScore": fundamental_score,
        "VolumeScore": volume_score,
        "DeliveryScore": delivery_score,
        "RiskScore": risk_score,

        "CombinedScore": total_score,
        "MaxScore": 100,
        "ImplementedMaxScore": 85,

        "AvailableMarks": (
            50 + fundamental.get("available_marks", 0)
        ),

        "FundamentalStatus": fundamental.get("status"),
        "FundamentalQualified": fundamental.get(
            "qualified", False
        ),

        "MarketCap": fundamental.get("market_cap_cr"),
        "PE": fundamental.get("pe"),
        "ROCE": fundamental.get("roce"),
        "ROE": fundamental.get("roe"),
        "DebtEquity": fundamental.get("debt_equity"),
        "PEG": fundamental.get("peg"),

        "SalesGrowth": fundamental.get("sales_growth"),
        "ProfitGrowth": fundamental.get("profit_growth"),

        "Sector": fundamental.get("sector"),
        "MissingData": fundamental.get("missing", []),
        "FailedRules": fundamental.get("failed", [])

    })

    return result


def rank_stocks(stocks):

    ranked = []
    review = []

    for stock in stocks:

        try:

            result = combined_ranking(stock)

            if (
                result["FundamentalQualified"]
                and result["CombinedScore"] is not None
            ):
                ranked.append(result)
            else:
                review.append(result)

        except Exception as error:

            review.append({
                **stock,
                "FundamentalStatus": "error",
                "Error": type(error).__name__
            })

    ranked.sort(
        key=lambda x: (
            x["CombinedScore"],
            x["VolumeScore"]
        ),
        reverse=True
    )

    for rank, stock in enumerate(ranked, 1):
        stock["Rank"] = rank

    return ranked, review
