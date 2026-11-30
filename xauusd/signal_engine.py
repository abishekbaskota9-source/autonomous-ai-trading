from __future__ import annotations
from indicators import enrich

def build_signal(raw):
    if raw is None or len(raw) < 205:
        raise ValueError("At least 205 candles are required to calculate EMA200 and indicators")
    df = enrich(raw).dropna()
    if df.empty:
        raise ValueError("Not enough valid candle history")
    row = df.iloc[-1]
    price = float(row["close"])
    atr = float(row["atr"])
    if not atr or atr <= 0:
        raise ValueError("ATR is unavailable")
    bullish = row["ema20"] > row["ema50"] > row["ema200"] and 50 < row["rsi"] < 70 and row["macd_hist"] > 0
    bearish = row["ema20"] < row["ema50"] < row["ema200"] and 30 < row["rsi"] < 50 and row["macd_hist"] < 0
    if bullish:
        side, score = "BUY", sum([row["ema20"] > row["ema50"], row["ema50"] > row["ema200"], 50 < row["rsi"] < 70, row["macd_hist"] > 0])
    elif bearish:
        side, score = "SELL", sum([row["ema20"] < row["ema50"], row["ema50"] < row["ema200"], 30 < row["rsi"] < 50, row["macd_hist"] < 0])
    else:
        side, score = "HOLD", 0
    levels = None
    if side == "BUY":
        levels = {"entry_reference": price, "stop_loss": price - 1.5*atr, "take_profit_1": price + 1.5*atr, "take_profit_2": price + 2.5*atr, "take_profit_3": price + 3.5*atr}
    elif side == "SELL":
        levels = {"entry_reference": price, "stop_loss": price + 1.5*atr, "take_profit_1": price - 1.5*atr, "take_profit_2": price - 2.5*atr, "take_profit_3": price - 3.5*atr}
    return {"signal": side, "rule_score": int(score), "score_out_of": 4, "confidence_is_probability": False,
            "price_reference": price, "levels": levels, "indicators": {"ema20": float(row["ema20"]), "ema50": float(row["ema50"]), "ema200": float(row["ema200"]), "rsi14": float(row["rsi"]), "macd": float(row["macd"]), "macd_signal": float(row["macd_signal"]), "macd_histogram": float(row["macd_hist"]), "bollinger_upper": float(row["bb_upper"]), "bollinger_mid": float(row["bb_mid"]), "bollinger_lower": float(row["bb_lower"]), "atr14": atr},
            "candle_time": row["time"].isoformat(), "method": "EMA trend + RSI + MACD rule set; ATR levels"}
