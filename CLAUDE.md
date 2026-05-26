# CLAUDE.md

This file provides guidance to Claude Code (claude.ai/code) when working with code in this repository.

## Project Overview

ASX ETF Alpha Engine — a low-frequency (weekly/monthly) quantitative prediction system for ASX-listed ETFs (VAS.AX, VGS.AX, A200.AX, NDQ.AX, ~5-10 total). Predicts 1-week / 4-week forward return direction or excess return. Designed to simulate a full production data-science pipeline (Macquarie/Canva JD scope).

## Commands

```bash
# Install dependencies
pip install -r requirements.txt

# Run data ingestion
python src/pipeline/ingest.py

# Run dbt transformations
dbt run

# Train model
python src/models/train.py

# Run backtests
python src/backtest/run.py

# Launch dashboard
streamlit run src/dashboard/app.py

# Run tests
pytest tests/
```

## Directory Structure

```
src/
  config.py       # centralised settings loaded from .env
  pipeline/       # Phase 1 — ingestion, scheduling, dbt integration
  features/       # Phase 2 — feature engineering
  models/         # Phase 2 — LightGBM, LSTM, sentiment model
  backtest/       # Phase 3 — strategy simulation, A/B testing
  dashboard/      # Phase 4 — Streamlit/Plotly app
dbt/
  models/
    staging/      # stg_etf_prices (raw layer)
    marts/        # fct_daily_returns (fact layer)
data/
  raw/            # never overwrite; not versioned in git
  processed/      # output of feature engineering
tests/
```

## Four-Phase Architecture & Detailed Steps

### Phase 1 — Data Engineering & Pipeline

**Goal:** Reproducible, automated data pipeline. No manual script runs.

| Step | Task |
|------|------|
| 1.1 | Scaffold project structure, `requirements.txt`, `.env`, `src/config.py` ✅ |
| 1.2 | Pull ETF price history with `yfinance`; save to `data/raw/etfs/` ✅ |
| 1.3 | Pull macro data (RBA rates, AUD/USD, commodities) via Alpha Vantage API |
| 1.4 | Write dbt models: `stg_etf_prices` → `fct_daily_returns` |
| 1.5 | Configure APScheduler / Airflow DAG for daily automated pulls |
| 1.6 | Load transformed data into DuckDB (`data/asx_etf.duckdb`) via `dbt-duckdb`; optionally swap to GCP BigQuery by setting `GCP_PROJECT_ID` in `.env` |

**Data sources:** `yfinance`, `AkShare`, Alpha Vantage, RBA  
**Storage:** Local DuckDB (default, file at `data/asx_etf.duckdb`) or GCP BigQuery (`USE_BIGQUERY=True`)

---

### Phase 2 — Feature Engineering & Modelling

**Goal:** Trained models with tracked experiments. Training data: ~150k rows (ASX200 constituents × 3 years daily), far richer than ETF-only approach.

#### Data source layers

```
Layer 1 — Price data
├── ASX200 constituents (~200 stocks, 3yr daily)   ← primary training universe
└── 10 target ETFs                                  ← final trading instruments

Layer 2 — Macro data
├── Australian: RBA cash rate, CPI, unemployment
├── Commodities: iron ore, copper, crude oil, gold
└── Cross-market: S&P500, NASDAQ, AUD/USD

Layer 3 — Sentiment
└── VIX fear index (^VIX via yfinance)
```

#### DuckDB table structure

```
raw_prices        ← 10 target ETF prices       (Phase 1, existing)
raw_stock_prices  ← ASX200 constituent prices  (Phase 2, new)
raw_macro         ← macro + cross-market data  (Phase 2, new)
factors           ← computed factor table      (Phase 2 output → Phase 3 input)
```

`factors` table schema:
```
date | etf_ticker | mom_63d | sharpe_mom | rba_rate_change | vix | sp500_ret | ...
```
One row per (date, ETF). This is the direct input to model training.

#### Airflow DAG update

```
Pull ETF prices    ─┐
Pull stock prices  ─┼→ Write DuckDB → Compute factors → Validate
Pull macro data    ─┘
(three pulls run in parallel)
```

#### ETF aggregation strategy

Constituent signals are aggregated to ETF level differently per ETF type — maintained in `config.py`:

| ETF type | Aggregation source |
|---|---|
| Broad AU (VAS, A200, STW) | Equal-weight mean of ASX200 constituent factors |
| Resources (QRE) | Heavy-weight BHP / RIO / FMG factors + iron ore / copper momentum |
| US-linked (NDQ) | Cross-market factors only (S&P500, NASDAQ, AUD/USD) — ASX200 not used |

Start with equal-weight; iterate to market-cap weight later.

**Known limitation:** Static ASX200 constituent list introduces survivorship bias. Note this in reporting — it is a known constraint, not an oversight.

#### Modelling steps

| Step | Task |
|------|------|
| 2.1 | Extend Phase 1 ingestion: add `raw_stock_prices` and `raw_macro` pulls |
| 2.2 | Price factors per constituent: momentum (21d/63d), volatility, trend, short-term reversal |
| 2.3 | Macro factors: RBA rate direction, CPI YoY, commodity momentum, AUD/USD change |
| 2.4 | Cross-market factors: prior-day US return, VIX level, AUD strength |
| 2.5 | Aggregate constituent factors → ETF-level factor table per aggregation strategy |
| 2.6 | Define labels: 1w / 4w forward return direction or excess return |
| 2.7 | LightGBM baseline — train, feature importance, walk-forward cross-validation |
| 2.8 | LSTM model — panel sequence modelling across all ETFs |
| 2.9 | HuggingFace sentiment on AFR headlines → numeric score as additional feature |
| 2.10 | MLflow experiment tracking for all runs |

---

### Phase 3 — Experiment Design & Metrics

**Goal:** Statistical proof that the AI model has a genuine edge.

| Step | Task |
|------|------|
| 3.1 | Strategy A: simple moving-average rotation |
| 3.2 | Strategy B: AI prediction signal |
| 3.3 | Backtest both: Sharpe ratio, max drawdown, win rate |
| 3.4 | A/B significance test: t-test, p-value, 95% confidence interval |
| 3.5 | Prophet / Statsmodels metric forecasting (Sharpe, volatility) |
| 3.6 | Growth accounting: decompose returns into market beta vs factor alpha |

---

### Phase 4 — Visualisation & Reporting

**Goal:** Interactive dashboard for non-technical stakeholders.

| Step | Task |
|------|------|
| 4.1 | Streamlit dashboard: ETF signals, backtest equity curves, A/B results |
| 4.2 | Plotly charts: price time-series, prediction vs actual, sentiment trend |
| 4.3 | Growth accounting breakdown panel |
| 4.4 | Written narrative report (conclusion-first, data-backed) |
| 4.5 | GitHub README and demo documentation |

---

## Configuration

All secrets and environment-specific values live in `.env` (see `.env.example`).  
`src/config.py` loads them and exposes typed constants — import from there, never call `os.getenv` directly in other modules.

Key toggles in `config.py`:
- `ETF_TICKERS` — list of target symbols
- `USE_BIGQUERY` — auto-detected from `GCP_PROJECT_ID` env var; defaults to DuckDB
- `DUCKDB_PATH` — path to the `.duckdb` file (default: `data/asx_etf.duckdb`)
- `HORIZONS` — prediction horizons in trading days
