"""Binance exchange wrapper using ccxt."""
from __future__ import annotations

import os
from dataclasses import dataclass

import ccxt
import pandas as pd


@dataclass
class OrderResult:
    id: str
    side: str
    amount: float
    price: float | None
    status: str


class BinanceClient:
    def __init__(
        self,
        api_key: str | None = None,
        api_secret: str | None = None,
        testnet: bool = True,
    ):
        self.testnet = testnet
        self.client = ccxt.binance(
            {
                "apiKey": api_key or os.getenv("BINANCE_API_KEY", ""),
                "secret": api_secret or os.getenv("BINANCE_API_SECRET", ""),
                "enableRateLimit": True,
                "options": {"defaultType": "spot"},
            }
        )
        if testnet:
            self.client.set_sandbox_mode(True)

    def fetch_ohlcv(self, symbol: str, timeframe: str = "1h", limit: int = 200) -> pd.DataFrame:
        rows = self.client.fetch_ohlcv(symbol, timeframe=timeframe, limit=limit)
        df = pd.DataFrame(rows, columns=["timestamp", "open", "high", "low", "close", "volume"])
        df["timestamp"] = pd.to_datetime(df["timestamp"], unit="ms")
        return df

    def fetch_balance(self, asset: str) -> float:
        bal = self.client.fetch_balance()
        return float(bal.get(asset, {}).get("free", 0.0))

    def market_order(self, symbol: str, side: str, amount: float) -> OrderResult:
        order = self.client.create_order(symbol, "market", side, amount)
        return OrderResult(
            id=str(order.get("id", "")),
            side=side,
            amount=float(order.get("amount") or amount),
            price=float(order["price"]) if order.get("price") else None,
            status=str(order.get("status", "")),
        )
