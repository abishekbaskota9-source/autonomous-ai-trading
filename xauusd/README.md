# XAUUSD Live Signals

Read-only XAUUSD signal terminal using MetaTrader 5 market data and Neon PostgreSQL persistence.

## Features
- MT5 bid/ask quote and OHLC candles
- M1, M5, M15, M30, H1, H4 and D1 analysis
- EMA 20/50/200, RSI(14), MACD(12,26,9), Bollinger Bands and ATR(14)
- BUY / SELL / HOLD signal with ATR-derived SL and TP1/TP2/TP3
- Persistent market ticks, candles, signals, status and audit schema in PostgreSQL
- Supplementary Binance BTCUSDT/ETHUSDT 24h context via /api/binance/context (not an XAUUSD feed)
- APIs: /api/health, /api/binance/context, /api/market, /api/signal, /api/signals/all, /api/signals/history, /api/database/health
- No order placement, modification or closing

## Requirements
- Windows 10/11 or Windows Server with MetaTrader 5 desktop terminal installed and logged in
- Python 3.11+
- Neon PostgreSQL DATABASE_URL

## Setup on the Windows machine that runs MT5
```powershell
cd xauusd
py -m venv .venv
.venv\Scripts\Activate.ps1
pip install -r requirements.txt
Copy-Item .env.example .env
# Edit .env: set DATABASE_URL and broker symbol if needed
uvicorn app:app --host 0.0.0.0 --port 8000
```
Restrict inbound network access to trusted IPs and put HTTPS/authentication in front of any public endpoint. Never expose MT5 or database credentials to browser code.

## Database
Run the SQL in `schema.sql` against the Neon database named `xauusd`. The schema is also provisioned automatically in the linked Neon project. Connection string is available from Neon Console or the project owner.

## Signal methodology
BUY requires EMA20 > EMA50 > EMA200, RSI between 50 and 70, and positive MACD histogram. SELL is the inverse with RSI between 30 and 50. Otherwise HOLD. ATR is used for illustrative levels. Rule score is not a probability or win-rate estimate.

## Safety
Signals are technical rule outputs, not financial advice. They must be independently backtested and forward-tested. Spread, contract size, broker symbol and execution conditions vary. Execution remains disabled in this build.
