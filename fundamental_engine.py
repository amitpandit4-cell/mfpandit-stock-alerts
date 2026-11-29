
import math
import json
import yfinance as yf


def safe_number(value):
    try:
        value = float(value)
        return value if math.isfinite(value) else None
    except (TypeError, ValueError):
        return None


def percentage(value):
    value = safe_number(value)
    return round(value * 100, 2) if value is not None else None


def quarterly_growth(statement, row):
    try:
        values = statement.loc[row].dropna()
        values = values.sort_index(ascending=False)

        if len(values) < 5:
            return None

        latest = safe_number(values.iloc[0])
        previous = safe_number(values.iloc[4])

        if latest is None or previous is None or previous <= 0:
            return None

        current_date = values.index[0]
        previous_date = values.index[4]

        if not 350 <= (current_date - previous_date).days <= 380:
            return None

        return round((latest / previous - 1) * 100, 2)

    except Exception:
        return None


def calculate_roce(balance, income):
    try:
        dates = sorted(
            set(balance.columns) & set(income.columns),
            reverse=True
        )

        if len(dates) < 2:
            return None

        current, previous = dates[:2]

        capital = []

        for date in [current, previous]:
            assets = safe_number(
                balance.loc["Total Assets", date]
            )
            liabilities = safe_number(
                balance.loc["Current Liabilities", date]
            )

            if assets is None or liabilities is None:
                return None

            capital.append(assets - liabilities)

        ebit = safe_number(income.loc["EBIT", current])
        average_capital = sum(capital) / 2

        if ebit is None or average_capital <= 0:
            return None

        return round(ebit / average_capital * 100, 2)

    except Exception:
        return None


def analyze_fundamentals(symbol):

    result = {
        "symbol": symbol,
        "status": "error",
        "source": "Yahoo Finance",
        "score": None,
        "max_score": 35
    }

    try:
        stock = yf.Ticker(symbol)
        info = stock.info

        quarterly = stock.quarterly_income_stmt
        balance = stock.balance_sheet
        income = stock.income_stmt

        market_cap = safe_number(info.get("marketCap"))
        debt_equity = safe_number(info.get("debtToEquity"))

        peg = safe_number(info.get("trailingPegRatio"))

        if peg is None:
            peg = safe_number(info.get("pegRatio"))

        result.update({
            "sector": info.get("sector"),
            "market_cap_cr": (
                round(market_cap / 10000000, 2)
                if market_cap is not None else None
            ),
            "pe": safe_number(info.get("trailingPE")),
            "roe": percentage(info.get("returnOnEquity")),
            "roce": calculate_roce(balance, income),
            "debt_equity": (
                round(debt_equity / 100, 4)
                if debt_equity is not None else None
            ),
            "peg": peg,
            "sales_growth": quarterly_growth(
                quarterly, "Total Revenue"
            ),
            "profit_growth": quarterly_growth(
                quarterly, "Net Income"
            )
        })

        rules = [
            ("market_cap_cr", lambda x: x > 200, 3),
            ("pe", lambda x: 0 < x < 60, 5),
            ("roce", lambda x: x > 15, 6),
            ("roe", lambda x: x > 15, 4),
            ("debt_equity", lambda x: 0 <= x < 0.5, 5),
            ("sales_growth", lambda x: x > 10, 5),
            ("profit_growth", lambda x: x > 15, 5),
            ("peg", lambda x: 0 < x < 2, 2)
        ]

        score = 0
        available_marks = 0
        passed = []
        failed = []
        missing = []

        for field, condition, marks in rules:

            value = result.get(field)

            if value is None:
                missing.append(field)
                continue

            available_marks += marks

            if condition(value):
                score += marks
                passed.append(field)
            else:
                failed.append(field)

        result.update({
            "score": score,
            "available_marks": available_marks,
            "passed": passed,
            "failed": failed,
            "missing": missing,
            "status": "partial" if missing else "complete",
            "qualified": not failed and not missing
        })

        if info.get("sector") == "Financial Services":
            result["qualified"] = False
            result["status"] = "sector_review"
            result["note"] = (
                "Financial companies require separate "
                "sector-specific valuation rules."
            )

        return result

    except Exception as error:
        result["error"] = type(error).__name__
        result["qualified"] = False
        return result


if __name__ == "__main__":

    print("MF PANDIT PRO V3")
    print("FUNDAMENTAL ENGINE TEST")
    print("=" * 50)

    test_stocks = [
        "HAL.NS",
        "ACMESOLAR.NS",
        "CHOICEIN.NS",
        "LODHA.NS",
        "BANKINDIA.NS"
    ]

    for symbol in test_stocks:

        print("\nAnalyzing:", symbol)

        result = analyze_fundamentals(symbol)

        print(json.dumps(result, indent=2))
        print("-" * 50)
