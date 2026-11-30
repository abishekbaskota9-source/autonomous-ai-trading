from __future__ import annotations
import os
from pathlib import Path
from fastapi import FastAPI, HTTPException, Query
from fastapi.responses import HTMLResponse
from dotenv import load_dotenv
from mt5_feed import MT5Feed, TIMEFRAMES
from signal_engine import build_signal

load_dotenv(Path(__file__).with_name(".env"))
app = FastAPI(title="XAUUSD AI Signal Terminal", version="0.1.0", description="Read-only MT5 gold market data and transparent technical signals.")
feed = MT5Feed()

@app.get("/", response_class=HTMLResponse)
def dashboard():
    page = Path(__file__).parent / "dashboard" / "index.html"
    return page.read_text(encoding="utf-8")

@app.get("/api/timeframes")
def timeframes():
    return {"timeframes": list(TIMEFRAMES.keys()), "default": os.getenv("DEFAULT_TIMEFRAME", "M5")}

@app.get("/api/health")
def health():
    return {"service": "online", "mt5": feed.status(), "execution": "disabled_read_only"}

@app.get("/api/market")
def market(timeframe: str = "M5", bars: int = Query(300, ge=220, le=2000)):
    try:
        quote = feed.quote()
        candles = feed.candles(timeframe, bars)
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
        return {"symbol": os.getenv("MT5_SYMBOL", "XAUUSD"), "timeframe": timeframe, **result}
    except Exception as exc:
        raise HTTPException(status_code=503, detail=str(exc))
