import os
from dotenv import load_dotenv

load_dotenv()

# Target ETFs — 10 ASX-listed ETFs across asset classes
ETF_TICKERS = [
    "VAS.AX",   # Vanguard Australian Shares — broad AU market
    "A200.AX",  # BetaShares Australia 200  — broad AU market
    "STW.AX",   # SPDR ASX 200              — broad AU market
    "VGS.AX",   # Vanguard Global Shares    — global developed markets
    "IVV.AX",   # iShares S&P 500           — US broad market
    "NDQ.AX",   # BetaShares NASDAQ 100     — US tech (cross-market factors only)
    "QRE.AX",   # BetaShares Global Resources — commodities / resources
    "GOLD.AX",  # BetaShares Gold Bullion   — gold
    "VGB.AX",   # Vanguard Australian Fixed Interest — bonds
    "IAA.AX",   # iShares Asia 50           — Asian markets
]

# Prediction horizons (in trading days)
HORIZONS = {"1w": 5, "4w": 20}

# Data source
ALPHA_VANTAGE_API_KEY = os.getenv("ALPHA_VANTAGE_API_KEY")

# Storage — BigQuery (cloud) or DuckDB (local)
USE_BIGQUERY = os.getenv("GCP_PROJECT_ID") is not None
GCP_PROJECT_ID = os.getenv("GCP_PROJECT_ID")
BIGQUERY_DATASET = os.getenv("BIGQUERY_DATASET", "asx_etf")

DUCKDB_PATH = os.getenv("DUCKDB_PATH", "data/asx_etf.duckdb")

# MLflow
MLFLOW_TRACKING_URI = os.getenv("MLFLOW_TRACKING_URI", "sqlite:///mlflow.db")
