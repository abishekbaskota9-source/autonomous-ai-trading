from __future__ import annotations
import os
from datetime import datetime, timezone
import pandas as pd

TIMEFRAMES = {"M1":"TIMEFRAME_M1","M5":"TIMEFRAME_M5","M15":"TIMEFRAME_M15","M30":"TIMEFRAME_M30","H1":"TIMEFRAME_H1","H4":"TIMEFRAME_H4","D1":"TIMEFRAME_D1"}

class MT5Feed:
    def __init__(self):
        self.mt5 = None
        self.error = None

    def connect(self) -> bool:
        try:
            import MetaTrader5 as mt5
            self.mt5 = mt5
            kwargs = {}
            path = os.getenv("MT5_PATH", "").strip()
            if path: kwargs["path"] = path
            login = os.getenv("MT5_LOGIN", "").strip()
            password = os.getenv("MT5_PASSWORD", "")
            server = os.getenv("MT5_SERVER", "").strip()
            if login and password and server:
                kwargs.update(login=int(login), password=password, server=server)
            if not mt5.initialize(**kwargs):
                self.error = f"MT5 initialize failed: {mt5.last_error()}"
                return False
            symbol = os.getenv("MT5_SYMBOL", "XAUUSD")
            if not mt5.symbol_select(symbol, True):
                self.error = f"Cannot select symbol {symbol}: {mt5.last_error()}"
                return False
            self.error = None
            return True
        except Exception as exc:
            self.error = str(exc)
            return False

    def status(self) -> dict:
        ok = self.connect()
        if not ok:
            return {"connected": False, "symbol": os.getenv("MT5_SYMBOL", "XAUUSD"), "error": self.error}
        info = self.mt5.terminal_info()
        account = self.mt5.account_info()
        return {"connected": True, "symbol": os.getenv("MT5_SYMBOL", "XAUUSD"),
                "terminal_connected": bool(info.connected) if info else False,
                "trade_allowed": bool(info.trade_allowed) if info else False,
                "account_currency": account.currency if account else None,
                "server": account.server if account else None}

    def quote(self) -> dict:
        if not self.connect():
            raise RuntimeError(self.error or "MT5 unavailable")
        symbol = os.getenv("MT5_SYMBOL", "XAUUSD")
        tick = self.mt5.symbol_info_tick(symbol)
        if tick is None:
            raise RuntimeError(f"No tick available for {symbol}: {self.mt5.last_error()}")
        return {"symbol": symbol, "bid": tick.bid, "ask": tick.ask, "last": tick.last,
                "spread": round(tick.ask - tick.bid, 6), "time": datetime.fromtimestamp(tick.time, timezone.utc).isoformat()}

    def candles(self, timeframe: str = "M5", bars: int = 300) -> pd.DataFrame:
        if timeframe not in TIMEFRAMES:
            raise ValueError(f"Unsupported timeframe: {timeframe}")
        if not self.connect():
            raise RuntimeError(self.error or "MT5 unavailable")
        tf = getattr(self.mt5, TIMEFRAMES[timeframe])
        symbol = os.getenv("MT5_SYMBOL", "XAUUSD")
        rates = self.mt5.copy_rates_from_pos(symbol, tf, 0, min(max(bars, 220), 2000))
        if rates is None or len(rates) == 0:
            raise RuntimeError(f"No candle data for {symbol} {timeframe}: {self.mt5.last_error()}")
        df = pd.DataFrame(rates)
        df["time"] = pd.to_datetime(df["time"], unit="s", utc=True)
        return df[["time","open","high","low","close","tick_volume","spread","real_volume"]]
