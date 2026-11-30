
from fundamental_engine import analyze_fundamentals
from delivery_engine import analyze_delivery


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

    # Volume Strength: 15 marks

    volume_score = max(
        0, min(15, round(volume / 3 * 15, 2))
    )

    # NSE Delivery Strength: 10 marks

    delivery = analyze_delivery(
        stock["Stock"],
        stock["Date"],
        delivery_history or []
    ) if stock.get("Date") else {
        "DeliveryStatus": "unavailable",
        "DeliveryScore": None,
        "DeliveryMaxScore": 5
    }

    raw_delivery_score = delivery.get("DeliveryScore")
    raw_delivery_max = delivery.get("DeliveryMaxScore", 5)

    delivery_score = None

    if (
        raw_delivery_score is not None
        and raw_delivery_max
        and raw_delivery_max > 0
    ):
        delivery_score = round(
            max(
                0,
                min(
                    10,
                    raw_delivery_score / raw_delivery_max * 10
                )
            ),
            2
        )

    # Risk Reward: DISABLED
    # Compatibility fields for existing dashboard

    risk = {
        "RiskStatus": "disabled",
        "RiskScore": None,
        "RiskMaxScore": 0,
        "RiskQualified": True
    }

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
            ),
            2
        )

    available_marks = (
        55
        + fundamental.get("available_marks", 0)
        + (10 if delivery_score is not None else 0)
    )

    result.update(delivery)
    result.update(risk)

    result.update({

        "TechnicalScore": technical_score,
        "FundamentalScore": fundamental_score,
        "VolumeScore": volume_score,
        "DeliveryScore": delivery_score,

        "TechnicalMaxScore": 40,
        "FundamentalMaxScore": 35,
        "VolumeMaxScore": 15,
        "DeliveryMaxScore": 10,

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
            x["DeliveryScore"],
            x["VolumeScore"],
            x["TechnicalScore"]
        ),

        reverse=True

    )

    for rank, stock in enumerate(ranked, 1):

        stock["Rank"] = rank

    return ranked, review
