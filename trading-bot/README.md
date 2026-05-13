# Trading bot

Bot mínimo que evalúa una estrategia SMA + RSI sobre Binance y avisa por Telegram.
Corre cada 15 min en GitHub Actions.

## ⚠️ Riesgos

- El trading real **puede causar pérdidas reales**. Esto no es asesoría financiera.
- GitHub Actions tiene **retrasos** y **límite mínimo de 5 min** entre runs;
  no sirve para estrategias de alta frecuencia.
- La estrategia incluida (cruce SMA + filtro RSI) es **didáctica**, no probada.
  Haz backtests serios antes de pasar a `live`.
- Empieza siempre en `TRADE_MODE=signal` y luego `paper` (testnet) antes de tocar `live`.

## Modos

| `TRADE_MODE` | Qué hace                          | Riesgo |
| ------------ | --------------------------------- | ------ |
| `signal`     | Solo manda alertas a Telegram     | 0      |
| `paper`      | Órdenes en **testnet** + alertas  | 0      |
| `live`       | Órdenes **reales** en Binance     | Alto   |

Para `live` también necesitas `LIVE_CONFIRM=YES` (doble confirmación).

## Setup local

```bash
cd trading-bot
pip install -r requirements.txt
cp .env.example .env
# Edita .env con tus credenciales
python bot.py
```

## Setup en GitHub Actions

1. **Crea un bot de Telegram**: habla con [@BotFather](https://t.me/BotFather), `/newbot`.
   Copia el token.
2. **Obtén tu chat_id**: envía cualquier mensaje al bot, luego abre
   `https://api.telegram.org/bot<TOKEN>/getUpdates` y busca `chat.id`.
3. **Crea API keys de Binance**:
   - Testnet (recomendado para empezar): https://testnet.binance.vision/
   - Mainnet (solo cuando estés seguro): activa "Enable Spot Trading", restringe por IP.
4. **Configura secrets** en `Settings → Secrets and variables → Actions`:
   - `TELEGRAM_BOT_TOKEN`
   - `TELEGRAM_CHAT_ID`
   - `BINANCE_API_KEY`
   - `BINANCE_API_SECRET`
   - `LIVE_CONFIRM` (solo si pasas a modo `live`, valor `YES`)
5. **Variables** (mismo menú, pestaña Variables) opcionales:
   - `SYMBOL`, `TIMEFRAME`, `TRADE_AMOUNT`, `TRADE_MODE`
6. El workflow corre cada 15 min. También puedes lanzarlo manual desde
   `Actions → trading-bot → Run workflow`.

## Estructura

```
trading-bot/
├── bot.py          # entry point
├── exchange.py     # wrapper ccxt sobre Binance
├── strategy.py     # lógica SMA + RSI
├── notifier.py     # Telegram
├── requirements.txt
└── .env.example
```

## Siguientes pasos sugeridos

- Backtest histórico (vectorbt, backtrader) antes de `live`.
- Persistir estado entre runs (cache de GitHub Actions o un gist) para
  evitar duplicar órdenes en señales que se repitan.
- Stop-loss / take-profit como órdenes OCO.
- Mover a un VPS si la latencia importa.
