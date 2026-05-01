# Binance Futures Testnet Trading Bot

A clean, production-ready Python CLI for placing orders on the [Binance USDT-M Futures Testnet](https://testnet.binancefuture.com).

---

## Features

| Feature | Detail |
|---|---|
| Order types | MARKET, LIMIT, STOP_MARKET |
| Sides | BUY, SELL |
| Input validation | Symbol, side, type, quantity, price, stop-price |
| Logging | Rotating file (`logs/trading_bot.log`) + coloured console |
| Error handling | API errors, network failures, bad input |
| Credentials | CLI flags **or** environment variables |

---

## Project Structure

```
trading_bot/
├── bot/
│   ├── __init__.py
│   ├── client.py          # Binance REST client (signing, requests, error handling)
│   ├── orders.py          # Order placement logic (market, limit, stop-market)
│   ├── validators.py      # Input validation helpers
│   └── logging_config.py  # Logging setup (file + console)
├── cli.py                 # CLI entry point (argparse)
├── logs/
│   └── trading_bot.log    # Sample log file
├── requirements.txt
└── README.md
```

---

## Setup

### 1 – Get Testnet API credentials

1. Go to (https://demo.binance.com/en/my/settings/api-management)
2. Log in with your GitHub account
3. Navigate to **API Key** → **Generate**
4. Copy your **API Key** and **Secret Key**
5. Copy .env and add your Binance Demo API keys:
   BINANCE_API_KEY=your_api_key_here
   BINANCE_API_SECRET=your_api_secret_here

### 2 – Clone and install

```bash
git clone https://github.com/<your-username>/trading-bot.git
cd trading-bot

python -m venv venv
source venv/bin/activate   # Windows: venv\Scripts\activate

pip install -r requirements.txt
```

### 3 – Set credentials (recommended)

```bash
export BINANCE_API_KEY="your_api_key_here"
export BINANCE_API_SECRET="your_api_secret_here"
```

Or pass them directly as flags (see examples below).

---

## How to Run

### MARKET order

```bash
python cli.py \
  --symbol BTCUSDT \
  --side BUY \
  --type MARKET \
  --quantity 0.001
```

### LIMIT order

```bash
python cli.py \
  --symbol BTCUSDT \
  --side SELL \
  --type LIMIT \
  --quantity 0.001 \
  --price 100000
```

### STOP_MARKET order (bonus type)

```bash
python cli.py \
  --symbol BTCUSDT \
  --side SELL \
  --type STOP_MARKET \
  --quantity 0.001 \
  --stop-price 95000
```

### Passing credentials as flags

```bash
python cli.py \
  --api-key YOUR_KEY \
  --api-secret YOUR_SECRET \
  --symbol ETHUSDT \
  --side BUY \
  --type MARKET \
  --quantity 0.01
```

---

## CLI Reference

| Flag | Required | Default | Description |
|---|---|---|---|
| `--api-key` | ✓* | `BINANCE_API_KEY` env | Testnet API key |
| `--api-secret` | ✓* | `BINANCE_API_SECRET` env | Testnet API secret |
| `--symbol` | ✓ | – | Trading pair (e.g. `BTCUSDT`) |
| `--side` | ✓ | – | `BUY` or `SELL` |
| `--type` | ✓ | – | `MARKET`, `LIMIT`, or `STOP_MARKET` |
| `--quantity` | ✓ | – | Order quantity |
| `--price` | LIMIT only | – | Limit price |
| `--stop-price` | STOP_MARKET only | – | Stop trigger price |
| `--tif` | | `GTC` | Time-in-force: `GTC`, `IOC`, `FOK` |
| `--base-url` | | testnet URL | Override base URL |
| `--log-dir` | | `logs/` | Directory for log files |

*Required unless set via environment variable.

---

## Sample Output

```
=======================================================
  ORDER REQUEST SUMMARY
=======================================================
  Symbol     : BTCUSDT
  Side       : BUY
  Type       : MARKET
  Quantity   : 0.001
=======================================================

=======================================================
  ORDER RESPONSE
=======================================================
  Order ID         : 4032467891
  Client Order ID  : x-Ee1HvkFz8Kq72nTpA3
  Symbol           : BTCUSDT
  Side             : BUY
  Type             : MARKET
  Status           : FILLED
  Orig Qty         : 0.001
  Executed Qty     : 0.001
  Avg Price        : 96823.50
=======================================================
  ✅  Order placed successfully!
=======================================================
```

---

## Logging

All API requests, responses, and errors are logged to **`logs/trading_bot.log`**.

- **Console** → INFO level (clean summary)
- **File** → DEBUG level (full request/response detail)
- Log files rotate at 5 MB, keeping 3 backups

---

## Assumptions

- The testnet base URL is `https://testnet.binancefuture.com` (USDT-M perpetual futures).
- Quantities and prices must be positive numbers; the bot does **not** auto-round to exchange tick/lot size — use values compatible with the instrument's filters.
- `STOP_MARKET` stop prices must differ from the current mark price by at least the exchange's minimum offset (typically 0.1%); the bot passes the value as-is and surfaces any API rejection with a clear error message.
- The `python-binance` library is intentionally **not** used — all API communication is done via direct REST calls (`httpx`) for maximum transparency and minimal dependencies.

---

## Dependencies

```
httpx>=0.27.0
```

Python 3.10+ required (uses `dict | None` union syntax).
