"""Simple SMA crossover + RSI filter strategy.

Signal logic:
- BUY when fast SMA crosses above slow SMA and RSI < rsi_overbought
- SELL when fast SMA crosses below slow SMA and RSI > rsi_oversold
- HOLD otherwise
"""
from __future__ import annotations

from dataclasses import dataclass
from typing import Literal

import pandas as pd

Signal = Literal["BUY", "SELL", "HOLD"]


@dataclass
class StrategyConfig:
    fast: int = 12
    slow: int = 26
    rsi_period: int = 14
    rsi_overbought: float = 70.0
    rsi_oversold: float = 30.0


def _rsi(series: pd.Series, period: int) -> pd.Series:
    delta = series.diff()
    gain = delta.clip(lower=0).rolling(period).mean()
    loss = (-delta.clip(upper=0)).rolling(period).mean()
    rs = gain / loss.replace(0, pd.NA)
    return 100 - (100 / (1 + rs))


@dataclass
class Decision:
    signal: Signal
    price: float
    fast_sma: float
    slow_sma: float
    rsi: float
    reason: str


def evaluate(df: pd.DataFrame, cfg: StrategyConfig = StrategyConfig()) -> Decision:
    close = df["close"].astype(float)
    fast = close.rolling(cfg.fast).mean()
    slow = close.rolling(cfg.slow).mean()
    rsi = _rsi(close, cfg.rsi_period)

    price = float(close.iloc[-1])
    f_now, f_prev = float(fast.iloc[-1]), float(fast.iloc[-2])
    s_now, s_prev = float(slow.iloc[-1]), float(slow.iloc[-2])
    r_now = float(rsi.iloc[-1])

    crossed_up = f_prev <= s_prev and f_now > s_now
    crossed_down = f_prev >= s_prev and f_now < s_now

    if crossed_up and r_now < cfg.rsi_overbought:
        return Decision("BUY", price, f_now, s_now, r_now, "SMA cross up + RSI ok")
    if crossed_down and r_now > cfg.rsi_oversold:
        return Decision("SELL", price, f_now, s_now, r_now, "SMA cross down + RSI ok")
    return Decision("HOLD", price, f_now, s_now, r_now, "no cross")
