from __future__ import annotations
import os
from pathlib import Path
from fastapi import FastAPI, HTTPException, Query
from fastapi.responses import HTMLResponse
from dotenv import load_dotenv
from mt5_feed import MT5Feed, TIMEFRAMES
from signal_engine import build_signal
from database_store import db_status, save_market, save_signal, recent_signals

load_dotenv(Path(__file__).with_name(".env"))
app = FastAPI(title="XAUUSD Live Signal Terminal", version="0.2.0", description="Read-only MT5 gold market data, persistent signals and technical analysis.")
feed = MT5Feed()

@app.get("/", response_class=HTMLResponse)
def dashboard():
    page = Path(__file__).parent / "dashboard" / "index.html"
    return page.read_text(encoding="utf-8")


@app.get("/api/binance/context")
def binance_context():
    """Supplementary Binance crypto-market context; never used as an XAUUSD price feed."""
    import json
    from urllib.request import Request, urlopen
    from urllib.error import URLError, HTTPError

    base = "https://api.binance.com/api/v3/ticker/24hr"
    output = {}
    errors = {}
    for symbol in ("BTCUSDT", "ETHUSDT"):
        try:
            request = Request(base + "?symbol=" + symbol, headers={"User-Agent": "XAUUSD-Signal-Terminal/1.0"})
            with urlopen(request, timeout=5) as response:
                item = json.loads(response.read().decode("utf-8"))
            output[symbol] = {
                "last_price": float(item["lastPrice"]),
                "price_change_percent_24h": float(item["priceChangePercent"]),
                "high_24h": float(item["highPrice"]),
                "low_24h": float(item["lowPrice"]),
                "quote_volume_24h": float(item["quoteVolume"]),
                "close_time": int(item["closeTime"]),
            }
        except (HTTPError, URLError, TimeoutError, ValueError, KeyError) as exc:
            errors[symbol] = str(exc)[:180]
    return {
        "provider": "Binance public market-data API",
        "market_type": "crypto_spot_context",
        "updated_at_utc": __import__("datetime").datetime.now(__import__("datetime").timezone.utc).isoformat(),
        "assets": output,
        "errors": errors,
        "xauusd_feed": False,
        "note": "BTC/ETH data is supplementary context only and is not a gold price or an XAUUSD trading signal.",
    }

@app.get("/api/timeframes")
def timeframes():
    return {"timeframes": list(TIMEFRAMES.keys()), "default": os.getenv("DEFAULT_TIMEFRAME", "M5")}

@app.get("/api/health")
def health():
    mt5 = feed.status()
    return {"service": "online", "mt5": mt5, "database": db_status(), "execution": "disabled_read_only"}

@app.get("/api/market")
def market(timeframe: str = "M5", bars: int = Query(300, ge=220, le=2000)):
    try:
        quote = feed.quote()
        candles = feed.candles(timeframe, bars)
        save_market(quote, candles, timeframe)
        records = candles.tail(300).copy()
        records["time"] = records["time"].astype(str)
        return {"quote": quote, "timeframe": timeframe, "candles": records.to_dict(orient="records")}
    except Exception as exc:
        raise HTTPException(status_code=503, detail=str(exc))

@app.get("/api/signal")
def signal(timeframe: str = "M15"):
    try:
        candles = feed.candles(timeframe, 500)
        result = build_signal(candles)
        symbol = os.getenv("MT5_SYMBOL", "XAUUSD")
        save_signal(symbol, timeframe, result)
        return {"symbol": symbol, "timeframe": timeframe, **result}
    except Exception as exc:
        raise HTTPException(status_code=503, detail=str(exc))

@app.get("/api/signals/all")
def all_signals():
    symbol = os.getenv("MT5_SYMBOL", "XAUUSD")
    output = []
    errors = {}
    for timeframe in TIMEFRAMES:
        try:
            candles = feed.candles(timeframe, 500)
            result = build_signal(candles)
            save_signal(symbol, timeframe, result)
            output.append({"symbol": symbol, "timeframe": timeframe, **result})
        except Exception as exc:
            errors[timeframe] = str(exc)[:240]
    return {"symbol": symbol, "signals": output, "errors": errors,
            "execution": "disabled_read_only", "generated_count": len(output)}

@app.get("/api/signals/history")
def signal_history(limit: int = Query(100, ge=1, le=500)):
    rows = recent_signals(limit)
    return {"signals": rows, "count": len(rows)}

@app.get("/api/database/health")
def database_health():
    return db_status()
