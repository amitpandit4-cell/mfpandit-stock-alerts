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
