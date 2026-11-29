
import json
import math
import time
import requests
import pandas as pd

from io import StringIO
from datetime import date, datetime, timedelta
from functools import lru_cache
from zoneinfo import ZoneInfo


BASE_URL = (
    "https://nsearchives.nseindia.com/products/content/"
)

SESSION = requests.Session()

SESSION.headers.update({
    "User-Agent": "MF-PANDIT-Research/1.0",
    "Accept": "text/csv,*/*"
})


@lru_cache(maxsize=50)
def download_bhavcopy(trade_date):

    filename = (
        f"sec_bhavdata_full_"
        f"{trade_date.strftime('%d%m%Y')}.csv"
    )

    try:
        response = SESSION.get(
            BASE_URL + filename,
            timeout=15
        )

        response.raise_for_status()

        df = pd.read_csv(
            StringIO(response.text),
            skipinitialspace=True
        )

        df.columns = df.columns.str.strip()

        required = [
            "SYMBOL",
            "SERIES",
            "DATE1",
            "TTL_TRD_QNTY",
            "DELIV_QTY",
            "DELIV_PER"
        ]

        if not all(c in df.columns for c in required):
            return None

        dates = pd.to_datetime(
            df["DATE1"].astype(str).str.strip(),
            format="%d-%b-%Y",
            errors="coerce"
        )

        if not dates.dt.date.eq(trade_date).all():
            return None

        df["SYMBOL"] = (
            df["SYMBOL"].astype(str).str.strip()
        )

        df["SERIES"] = (
            df["SERIES"].astype(str).str.strip()
        )

        df = df[df["SERIES"] == "EQ"].copy()

        if df.empty:
            return None

        for column in [
            "TTL_TRD_QNTY",
            "DELIV_QTY",
            "DELIV_PER"
        ]:

            df[column] = pd.to_numeric(
                df[column],
                errors="coerce"
            )

        return df

    except Exception as error:

        print(
            "NSE data unavailable:",
            trade_date,
            type(error).__name__
        )

        return None


def get_delivery_history(end_date, sessions=21):

    history = []
    current = end_date

    for _ in range(45):

        df = download_bhavcopy(current)

        if df is not None:

            history.append((current, df))

            print("NSE Bhavcopy loaded:", current)

            if len(history) >= sessions:
                break

        current -= timedelta(days=1)

        time.sleep(0.3)

    return history


def valid_delivery(row):

    try:
        traded = float(row["TTL_TRD_QNTY"])
        quantity = float(row["DELIV_QTY"])
        percent = float(row["DELIV_PER"])

        return (
            all(math.isfinite(v) for v in [
                traded, quantity, percent
            ])
            and traded > 0
            and 0 <= quantity <= traded
            and 0 <= percent <= 100
            and abs(
                quantity / traded * 100 - percent
            ) <= 0.15
        )

    except Exception:
        return False


def analyze_delivery(symbol, trade_date, history):

    symbol = symbol.removesuffix(".NS")

    if isinstance(trade_date, str):
        trade_date = date.fromisoformat(trade_date)

    result = {
        "DeliveryStatus": "unavailable",
        "DeliveryDate": None,
        "DeliveryQuantity": None,
        "DeliveryPercent": None,
        "AvgDelivery5D": None,
        "AvgDelivery20D": None,
        "AvgDeliveryPercent5D": None,
        "AvgDeliveryPercent20D": None,
        "DeliveryRatio5D": None,
        "DeliveryRatio20D": None,
        "DeliveryScore": None,
        "DeliveryMaxScore": 5,
        "DeliverySource": "NSE Bhavcopy"
    }

    records = {}

    for day, df in history:

        if day > trade_date:
            continue

        rows = df[df["SYMBOL"] == symbol]

        if len(rows) != 1:
            records[day] = None
            continue

        row = rows.iloc[0]

        records[day] = (
            row if valid_delivery(row) else None
        )

    today = records.get(trade_date)

    if today is None:
        return result

    result.update({
        "DeliveryDate": trade_date.isoformat(),
        "DeliveryQuantity": int(today["DELIV_QTY"]),
        "DeliveryPercent": float(today["DELIV_PER"]),
        "DeliveryStatus": "partial"
    })

    previous = [
        records[d]
        for d in sorted(records, reverse=True)
        if d < trade_date
    ]

    def calculate_average(window):

        rows = previous[:window]

        if len(rows) < window:
            return None, None

        if any(row is None for row in rows):
            return None, None

        avg_qty = sum(
            float(row["DELIV_QTY"]) for row in rows
        ) / window

        avg_percent = sum(
            float(row["DELIV_PER"]) for row in rows
        ) / window

        return avg_qty, avg_percent

    avg5, pct5 = calculate_average(5)
    avg20, pct20 = calculate_average(20)

    quantity = result["DeliveryQuantity"]
    percent = result["DeliveryPercent"]

    ratio5 = quantity / avg5 if avg5 else None
    ratio20 = quantity / avg20 if avg20 else None

    result.update({
        "AvgDelivery5D": (
            round(avg5) if avg5 is not None else None
        ),
        "AvgDelivery20D": (
            round(avg20) if avg20 is not None else None
        ),
        "AvgDeliveryPercent5D": (
            round(pct5, 2) if pct5 is not None else None
        ),
        "AvgDeliveryPercent20D": (
            round(pct20, 2) if pct20 is not None else None
        ),
        "DeliveryRatio5D": (
            round(ratio5, 2) if ratio5 is not None else None
        ),
        "DeliveryRatio20D": (
            round(ratio20, 2) if ratio20 is not None else None
        )
    })

    if ratio5 is None or ratio20 is None:
        return result

    score = 0

    if percent >= 40:
        score += 1

    if percent >= pct20:
        score += 1

    if ratio5 >= 1.5:
        score += 1

    if ratio20 >= 1.5:
        score += 1

    if ratio20 >= 2:
        score += 1

    result["DeliveryScore"] = score
    result["DeliveryStatus"] = "complete"

    return result


if __name__ == "__main__":

    print("MF PANDIT PRO V5")
    print("NSE DELIVERY ENGINE TEST")
    print("=" * 50)

    today = datetime.now(
        ZoneInfo("Asia/Kolkata")
    ).date()

    history = get_delivery_history(today)

    if not history:

        print("NSE DELIVERY DATA UNAVAILABLE")
        raise SystemExit(1)

    latest_date = history[0][0]

    print("Latest available NSE date:", latest_date)
    print("Reports loaded:", len(history))

    for symbol in ["HAL.NS", "LODHA.NS", "RELIANCE.NS"]:

        print("\nAnalyzing:", symbol)

        result = analyze_delivery(
            symbol,
            latest_date,
            history
        )

        print(json.dumps(result, indent=2))
        print("-" * 50)

    print("DELIVERY ENGINE TEST COMPLETED")
