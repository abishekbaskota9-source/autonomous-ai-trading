# XAUUSD Live Signals

A standalone, read-only XAUUSD signal terminal built on the existing autonomous-ai-trading repository. This implementation reads market data from a locally running MetaTrader 5 terminal and publishes analysis only. It never places, modifies, or closes orders.

## Features
- MT5 bid/ask quote and OHLC candles
- M1, M5, M15, M30, H1, H4 and D1 timeframes
- EMA 20/50/200, RSI(14), MACD(12,26,9), Bollinger Bands and ATR(14)
- Rule-based BUY / SELL / HOLD signal with entry reference, ATR-based stop and targets
- FastAPI endpoints and a responsive dark dashboard
- No hard-coded or simulated live prices; unavailable data is shown as disconnected

## Requirements
- Windows 10/11 or Windows Server
- MetaTrader 5 desktop terminal installed, logged in and connected to a broker demo/live account
- Python 3.11+
- A broker symbol for gold (default XAUUSD; change MT5_SYMBOL if broker uses GOLD or XAUUSD.a)

## Run on the Windows machine that runs MT5
```powershell
cd xauusd
py -m venv .venv
.venv\Scripts\Activate.ps1
pip install -r requirements.txt
Copy-Item .env.example .env
uvicorn app:app --host 127.0.0.1 --port 8000
```
Open http://127.0.0.1:8000. Keep the terminal open and logged in. The MT5 Python package communicates with a local terminal; a Linux-only deployment cannot directly use this connector.

## Environment
See `.env.example`. Do not commit broker passwords, API keys, or account credentials. The app does not need MT5 credentials when the desktop terminal is already logged in.

## API
- `GET /api/health`
- `GET /api/market?timeframe=M5&bars=300`
- `GET /api/signal?timeframe=M15`
- `GET /api/timeframes`

## Signal methodology
The first version is deterministic and transparent, not a machine-learning prediction. BUY requires EMA20 > EMA50 > EMA200, RSI between 50 and 70, and positive MACD histogram. SELL is the inverse with RSI between 30 and 50. Otherwise HOLD. ATR is used for illustrative risk levels. Signal confidence is a rule score, not a probability or win-rate estimate.

## Safety
Read-only signals only. No order execution is implemented. Backtest and forward-test before relying on any signal. Trading leveraged CFDs/forex can cause substantial losses. Prices, spreads, contract sizes and symbol names are broker-specific.
