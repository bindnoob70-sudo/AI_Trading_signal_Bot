# 📈 Indian Market Telegram Trading Signal Bot

An AI-assisted **BUY/SELL signal bot** for the Indian stock market (NSE/BSE, F&O,
NIFTY / BANKNIFTY / FINNIFTY). It analyses price action + the option chain,
applies strict risk filters, and pushes clean alerts to Telegram.

> ⚠️ **Disclaimer:** Trading involves financial risk. Signals are
> probability-based and **not guaranteed**. This is educational software, not
> financial advice. Test in **paper mode** before risking real capital.

---

## ✨ Features

| Area | What it does |
|------|--------------|
| **Signals** | Entry, Stop Loss, Target 1/2, Risk:Reward, Confidence score, reasons |
| **Indicators** | VWAP, EMA(9/21/50), RSI, MACD, ATR, volume vs average |
| **Options** | OI buildup, PCR, Max Pain, ATM IV, suggested strike (CE/PE) |
| **Risk** | 1% max risk/trade, position sizing, RR ≥ 1:2, min confirmations |
| **Live management** | Auto-monitors open trades → Target / Stop-Loss alerts |
| **Telegram** | `/signals /market /nifty /banknifty /oi /positions /summary /settings` |
| **Webhook** | TradingView → FastAPI → AI validation → risk filter → Telegram |
| **Brokers** | Pluggable: Zerodha Kite, Angel One SmartAPI, Upstox (+ paper demo) |
| **Storage** | SQLite/Postgres trade log + daily win-rate analytics |

---

## 🗺️ Roadmap (Root Map)

```
                          ┌────────────────────────────────────────────┐
                          │              DATA SOURCES                    │
                          │  Zerodha Kite · Angel One · Upstox · Paper   │
                          └───────────────────────┬──────────────────────┘
                                                  │  (broker-agnostic interface)
                                                  ▼
   TradingView ── webhook ──►  ┌──────────────────────────────────────┐
                               │           SIGNAL ENGINE              │
                               │  Indicators + Option analytics       │
                               │  → confluence / confirmations        │
                               └──────────────┬───────────────────────┘
                                              ▼
                               ┌──────────────────────────────────────┐
                               │            RISK FILTER               │
                               │  ≥3 confirmations · vol>avg ·        │
                               │  RR≥1:2 · confidence≥70%            │
                               └──────────────┬───────────────────────┘
                                              ▼
                               ┌──────────────────────────────────────┐
                               │         TELEGRAM ALERT              │
                               │  Entry / SL / T1 / T2 / RR / Conf    │
                               └──────────────┬───────────────────────┘
                                              ▼
                               ┌──────────────────────────────────────┐
                               │       TRADE MONITOR (live)          │
                               │  Target-hit / SL-hit / trail alerts  │
                               └──────────────┬───────────────────────┘
                                              ▼
                                   SQLite/Postgres + daily summary
```

### Phased delivery plan

- **Phase 1 — MVP (this repo):** paper-mode signals, all indicators, Telegram
  commands, webhook, trade monitor, SQLite. ✅
- **Phase 2 — Live data:** wire one broker (Kite/Angel/Upstox), real option
  chain assembly, NSE market-overview source, India VIX, FII/DII.
- **Phase 3 — Intelligence:** ML confidence scoring (XGBoost/LightGBM),
  sentiment + news filtering, Smart-Money-Concepts module.
- **Phase 4 — Execution:** auto-trailing SL, position sizing per account,
  optional auto-execution via broker order APIs, multi-account.
- **Phase 5 — Scale:** Postgres + Redis, multi-symbol scanning, Hindi/English,
  voice alerts, web dashboard + portfolio analytics.

---

## 📁 Project structure

```
trading-signal-bot/
├── main.py                     # entrypoint: bot | webhook | scan
├── requirements.txt
├── .env.example                # copy to .env and fill in
├── Dockerfile / Procfile / render.yaml
├── app/
│   ├── config.py               # typed settings from .env
│   ├── models.py               # Candle, OptionChain, Signal, ...
│   ├── data/
│   │   ├── base.py             # MarketDataProvider interface
│   │   ├── factory.py          # picks provider from DATA_PROVIDER
│   │   └── providers/          # paper, kite, angelone, upstox
│   ├── indicators/
│   │   ├── technical.py        # VWAP, EMA, RSI, MACD, ATR
│   │   └── options.py          # PCR, max pain, OI bias, strike pick
│   ├── strategy/
│   │   ├── signal_engine.py    # confluence + filter rules
│   │   ├── risk_manager.py     # sizing, RR, risk level
│   │   └── monitor.py          # live target/SL tracking
│   ├── bot/
│   │   ├── telegram_bot.py     # Application + jobs (auto-scan, monitor)
│   │   ├── handlers.py         # /start /signals /nifty ...
│   │   ├── formatters.py       # Telegram message layouts (EN/HI)
│   │   └── notifier.py         # outbound send for webhook/scheduler
│   ├── webhook/server.py       # FastAPI TradingView endpoint
│   └── storage/db.py           # SQLAlchemy trade log + analytics
└── tests/test_pipeline.py
```

---

## 🚀 Step-by-step setup

### 1. Clone & install
```bash
git clone <your-repo-url>
cd trading-signal-bot
python -m venv .venv
source .venv/bin/activate          # Windows: .venv\Scripts\activate
pip install -r requirements.txt
```

### 2. Configure
```bash
cp .env.example .env
```
For a **first run you need nothing** — `DATA_PROVIDER=paper` generates simulated
data. To send Telegram messages, add a bot token (step 4).

### 3. Try it offline (no keys needed)
```bash
python main.py scan          # prints generated signals to the console
pytest -q                    # run the test suite
```

### 4. Create your Telegram bot
1. Open Telegram → **@BotFather** → `/newbot` → copy the **BOT TOKEN**.
2. Put it in `.env` as `TELEGRAM_BOT_TOKEN`.
3. Get your chat id: message your bot, then visit
   `https://api.telegram.org/bot<TOKEN>/getUpdates` and copy `chat.id`
   (for a channel use `@yourchannel`). Set `TELEGRAM_CHAT_ID`.

### 5. Run the bot
```bash
python main.py bot           # polling + auto-scan + trade monitor
```
Now message your bot: `/start`, `/signals`, `/nifty`, `/oi NIFTY`, `/summary`.

### 6. Run the TradingView webhook (optional)
```bash
python main.py webhook       # FastAPI on :8000
```
In TradingView → alert → **Webhook URL** `http://<host>:8000/webhook/tradingview`
with this message body:
```json
{
  "secret": "your-WEBHOOK_SECRET",
  "symbol": "BANKNIFTY",
  "action": "BUY CE",
  "entry": 525, "stop_loss": 495, "target1": 560, "target2": 590,
  "confidence": 87, "timeframe": "5 Min",
  "reasons": ["VWAP breakout", "OI buildup"],
  "validate": true
}
```
`validate:true` re-checks the setup through the AI engine + risk filter before
alerting.

### 7. Go live with real market data
Set `DATA_PROVIDER` to `kite`, `angelone`, or `upstox` and fill the matching
credentials in `.env`. Install the broker SDK (uncomment in `requirements.txt`).
See provider files under `app/data/providers/` for the exact token flow — the
broker-agnostic interface means **no other code changes** are needed.

> **Option chain note:** Kite/Angel need the instruments/scrip-master dump to map
> symbols → tokens before assembling a chain (integration point marked in code).
> Upstox exposes a ready `/option/chain` REST endpoint and is wired already.

---

## ⚙️ Configuration reference (.env)

| Key | Default | Meaning |
|-----|---------|---------|
| `DATA_PROVIDER` | `paper` | `paper`/`kite`/`angelone`/`upstox` |
| `MAX_RISK_PER_TRADE` | `0.01` | 1% of capital per trade |
| `MIN_RISK_REWARD` | `2.0` | minimum 1:2 |
| `MIN_CONFIRMATIONS` | `3` | aligned signals required |
| `MIN_CONFIDENCE` | `70` | min confidence score |
| `CAPITAL` | `100000` | used for position sizing |
| `WATCHLIST` | `NIFTY,BANKNIFTY,FINNIFTY` | scan universe |
| `SCAN_INTERVAL_SECONDS` | `60` | auto-scan frequency |
| `LANGUAGE` | `en` | `en` / `hi` |

---

## ☁️ Deploy

- **Docker:** `docker build -t signal-bot . && docker run --env-file .env signal-bot`
- **Render:** push to GitHub, use the included `render.yaml` (web = webhook,
  worker = bot). Set secrets in the dashboard.
- **Railway / Heroku-style:** uses the `Procfile` (`web` + `worker`).
- **VPS (DigitalOcean/AWS):** run under `systemd`/`pm2`/`tmux`:
  `python main.py bot` and `python main.py webhook`.

---

## 🧪 Telegram commands

| Command | Function |
|---------|----------|
| `/start` | intro + command list |
| `/signals` | scan now & push latest signals |
| `/market` | market overview (trend, VIX, FII/DII) |
| `/nifty` | NIFTY technical snapshot |
| `/banknifty` | BANKNIFTY technical snapshot |
| `/oi <SYMBOL>` | option-chain analysis (PCR, max pain, strike) |
| `/positions` | active trades |
| `/summary` | today's win-rate / PnL |
| `/settings` | current risk configuration |

---

## 🛡️ Risk rules enforced

A signal is emitted **only** when **all** hold:
- ≥ `MIN_CONFIRMATIONS` confirmations align (VWAP/EMA/RSI/MACD/volume/OI/PCR)
- volume above its 20-period average
- risk-reward ≥ `MIN_RISK_REWARD`
- confidence ≥ `MIN_CONFIDENCE`

Position size = `floor(capital × risk% / (entry − stop_loss))`. Losses are never
averaged.
