import yfinance as yf
from src.config import ETF_TICKERS

RAW_DIR = "data/raw/etfs"


def ingest_etfs():
    import os
    os.makedirs(RAW_DIR, exist_ok=True)

    for ticker in ETF_TICKERS:
        print(f"Downloading {ticker}...")
        df = yf.download(ticker, period="max", auto_adjust=True)

        if df.empty:
            print(f"  WARNING: no data returned for {ticker}, skipping.")
            continue

        df.reset_index(inplace=True)
        df.to_csv(f"{RAW_DIR}/{ticker}.csv", index=False)
        print(f"  Saved {len(df)} rows.")


if __name__ == "__main__":
    ingest_etfs()
