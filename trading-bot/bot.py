"""Trading bot entry point.

Modes (TRADE_MODE env var):
    signal  -> only sends Telegram alerts. No orders. (default)
    paper   -> testnet orders + alerts.
    live    -> real Binance orders + alerts. Requires LIVE_CONFIRM=YES.

Run locally:
    python bot.py

Run on schedule via .github/workflows/trading-bot.yml.
"""
from __future__ import annotations

import os
import sys
import traceback

from dotenv import load_dotenv

from exchange import BinanceClient
from notifier import TelegramNotifier
from strategy import StrategyConfig, evaluate

load_dotenv()

SYMBOL = os.getenv("SYMBOL", "BTC/USDT")
TIMEFRAME = os.getenv("TIMEFRAME", "1h")
TRADE_MODE = os.getenv("TRADE_MODE", "signal").lower()
TRADE_AMOUNT = float(os.getenv("TRADE_AMOUNT", "0.0001"))
LIVE_CONFIRM = os.getenv("LIVE_CONFIRM", "")


def format_alert(symbol: str, timeframe: str, decision, mode: str) -> str:
    return (
        f"*{decision.signal}* `{symbol}` @ `{decision.price:.2f}`\n"
        f"tf: `{timeframe}` | mode: `{mode}`\n"
        f"fast SMA: `{decision.fast_sma:.2f}` | slow SMA: `{decision.slow_sma:.2f}`\n"
        f"RSI: `{decision.rsi:.1f}`\n"
        f"_{decision.reason}_"
    )


def run() -> int:
    notifier = TelegramNotifier()

    if TRADE_MODE == "live" and LIVE_CONFIRM != "YES":
        msg = "TRADE_MODE=live requires LIVE_CONFIRM=YES. Aborting."
        print(msg)
        notifier.send(f"⚠️ {msg}")
        return 2

    testnet = TRADE_MODE != "live"
    client = BinanceClient(testnet=testnet)

    df = client.fetch_ohlcv(SYMBOL, timeframe=TIMEFRAME, limit=200)
    decision = evaluate(df, StrategyConfig())

    alert = format_alert(SYMBOL, TIMEFRAME, decision, TRADE_MODE)
    print(alert)

    if decision.signal == "HOLD":
        # Silent on HOLD to avoid noise; uncomment to receive all checks.
        # notifier.send(alert)
        return 0

    notifier.send(alert)

    if TRADE_MODE == "signal":
        return 0

    side = "buy" if decision.signal == "BUY" else "sell"
    try:
        result = client.market_order(SYMBOL, side, TRADE_AMOUNT)
        notifier.send(
            f"✅ order `{result.id}` {result.side} {result.amount} {SYMBOL} status={result.status}"
        )
    except Exception as exc:  # noqa: BLE001
        notifier.send(f"❌ order failed: `{exc}`")
        raise

    return 0


if __name__ == "__main__":
    try:
        sys.exit(run())
    except Exception:
        traceback.print_exc()
        try:
            TelegramNotifier().send(f"💥 bot crashed:\n```\n{traceback.format_exc()[-1500:]}\n```")
        except Exception:
            pass
        sys.exit(1)
