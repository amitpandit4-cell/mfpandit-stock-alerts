
    print("NSE Reports Loaded:", len(delivery_history))

    latest_delivery_date = (
        delivery_history[0][0].isoformat()
        if delivery_history else None
    )

    print("Latest Delivery Date:", latest_delivery_date)

    # Combined Ranking Engine V6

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

    ranked = sorted(
        validated,
        key=lambda x: (
            x["CombinedScore"],
            x["DeliveryScore"],
            x["VolumeScore"],
            x["TechnicalScore"]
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

    print("Combined Qualified:", len(ranked))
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
            f"Volume Score: {stock['VolumeScore']}/15\n"
            f"Delivery Score: {stock['DeliveryScore']}/10\n"
            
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

    message += "\nRisk Reward filter: Disabled.\n"
    message += "Research watchlist only."

    # Dashboard Report

    report = {

        "system": "MF PANDIT PRO V6",

        "strategy": "Technical + Fundamental + Volume + Delivery",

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
