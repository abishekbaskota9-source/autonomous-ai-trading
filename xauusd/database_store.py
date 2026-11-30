from __future__ import annotations
import json
import os
from datetime import datetime
from typing import Any
import psycopg
from psycopg.rows import dict_row

def _connect():
    url = os.getenv("DATABASE_URL", "").strip()
    if not url:
        return None
    return psycopg.connect(url, row_factory=dict_row, connect_timeout=5)

def db_status() -> dict:
    try:
        conn = _connect()
        if conn is None:
            return {"connected": False, "reason": "DATABASE_URL_NOT_CONFIGURED"}
        with conn:
            with conn.cursor() as cur:
                cur.execute("SELECT current_database() AS database, NOW() AS server_time")
                row = cur.fetchone()
        conn.close()
        return {"connected": True, "database": row["database"], "server_time": row["server_time"].isoformat()}
    except Exception as exc:
        return {"connected": False, "reason": str(exc)[:240]}

def save_market(quote: dict, candles, timeframe: str) -> None:
    conn = _connect()
    if conn is None:
        return
    symbol = quote["symbol"]
    with conn:
        with conn.cursor() as cur:
            cur.execute("""INSERT INTO market_ticks(symbol,bid,ask,last_price,spread,broker_time)
                VALUES (%s,%s,%s,%s,%s,%s)""",
                (symbol, quote["bid"], quote["ask"], quote.get("last"), quote["spread"], quote["time"]))
            rows = candles.to_dict(orient="records")
            cur.executemany("""INSERT INTO market_candles
                (symbol,timeframe,candle_time,open,high,low,close,tick_volume,spread,real_volume)
                VALUES (%s,%s,%s,%s,%s,%s,%s,%s,%s,%s)
                ON CONFLICT(symbol,timeframe,candle_time) DO UPDATE SET
                open=EXCLUDED.open,high=EXCLUDED.high,low=EXCLUDED.low,close=EXCLUDED.close,
                tick_volume=EXCLUDED.tick_volume,spread=EXCLUDED.spread,real_volume=EXCLUDED.real_volume""",
                [(symbol,timeframe,r["time"],r["open"],r["high"],r["low"],r["close"],
                  r.get("tick_volume"),r.get("spread"),r.get("real_volume")) for r in rows])
            cur.execute("""UPDATE system_status SET service_status='online',mt5_connected=TRUE,
                symbol=%s,last_tick_at=%s,last_candle_at=%s,last_error=NULL,updated_at=NOW() WHERE id=1""",
                (symbol, quote["time"], candles.iloc[-1]["time"]))

def save_signal(symbol: str, timeframe: str, result: dict) -> None:
    conn = _connect()
    if conn is None:
        return
    levels = result.get("levels") or {}
    candle_time = result["candle_time"]
    signal_key = f"{symbol}:{timeframe}:{candle_time}"
    with conn:
        with conn.cursor() as cur:
            cur.execute("""INSERT INTO signals
                (signal_key,symbol,timeframe,side,rule_score,score_out_of,price_reference,
                 entry_reference,stop_loss,take_profit_1,take_profit_2,take_profit_3,
                 indicators,method,candle_time)
                VALUES (%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s::jsonb,%s,%s)
                ON CONFLICT(signal_key) DO NOTHING""",
                (signal_key,symbol,timeframe,result["signal"],result["rule_score"],result["score_out_of"],
                 result["price_reference"],levels.get("entry_reference"),levels.get("stop_loss"),
                 levels.get("take_profit_1"),levels.get("take_profit_2"),levels.get("take_profit_3"),
                 json.dumps(result["indicators"]),result["method"],candle_time))
            cur.execute("""UPDATE signals SET status='SUPERSEDED'
                WHERE symbol=%s AND timeframe=%s AND signal_key<>%s AND status='ACTIVE'""",
                (symbol,timeframe,signal_key))

def recent_signals(limit: int = 100) -> list[dict[str, Any]]:
    conn = _connect()
    if conn is None:
        return []
    with conn:
        with conn.cursor() as cur:
            cur.execute("""SELECT id,symbol,timeframe,side,rule_score,score_out_of,
                price_reference,entry_reference,stop_loss,take_profit_1,take_profit_2,take_profit_3,
                indicators,method,candle_time,created_at,status
                FROM signals ORDER BY created_at DESC LIMIT %s""", (limit,))
            rows = cur.fetchall()
    conn.close()
    for row in rows:
        for key in ("candle_time","created_at"):
            if row.get(key): row[key] = row[key].isoformat()
    return rows
