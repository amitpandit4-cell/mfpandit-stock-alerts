import pandas as pd
import requests
from io import StringIO

INDEX_URLS = {
    "NIFTY50": (
        "https://www.niftyindices.com/"
        "IndexConstituent/ind_nifty50list.csv"
    ),
    "NIFTY200": (
        "https://www.niftyindices.com/"
        "IndexConstituent/ind_nifty200list.csv"
    ),
    "NIFTY500": (
        "https://www.niftyindices.com/"
        "IndexConstituent/ind_nifty500list.csv"
    ),
}

def get_stock_universe(index="NIFTY500"):
    index = index.upper().replace(" ", "")

    if index not in INDEX_URLS:
        raise ValueError("Unsupported index: " + index)

    headers = {
        "User-Agent": "Mozilla/5.0",
        "Accept": "text/csv,*/*"
    }

    response = requests.get(
        INDEX_URLS[index],
        headers=headers,
        timeout=30
    )

    response.raise_for_status()

    df = pd.read_csv(StringIO(response.text))
    df.columns = df.columns.str.strip()

    if "Symbol" not in df.columns:
        raise ValueError("Symbol column not found")

    symbols = (
        df["Symbol"]
        .dropna()
        .astype(str)
        .str.strip()
        .str.upper()
    )

    stocks = sorted({
        symbol + ".NS"
        for symbol in symbols
        if symbol
    })

    
    expected = int(index.replace("NIFTY", ""))

    if not expected <= len(stocks) <= expected + 5:
        raise ValueError(
            f"Expected around {expected} stocks, "
            f"received {len(stocks)}"
        )

    if len(stocks) != expected:
        print(
            f"WARNING: Expected {expected} stocks, "
            f"received {len(stocks)}. Verify constituents."
        )


    print(f"{index}: {len(stocks)} stocks loaded")

    return stocks


if __name__ == "__main__":
    stocks = get_stock_universe("NIFTY500")

    print("MF PANDIT PRO")
    print("Stock Universe:", len(stocks))
    print("First 10 Stocks:", stocks[:10])
