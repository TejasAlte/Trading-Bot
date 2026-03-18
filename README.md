# Binance Futures Testnet Trading Bot

A clean, production-quality Python CLI for placing orders on **Binance USDT-M Futures Testnet**.

---

## Features

| Feature        | Detail                                                          |
|----------------|-----------------------------------------------------------------|
| Order types    | MARKET, LIMIT, STOP_MARKET *(bonus)*, STOP/Stop-Limit *(bonus)* |
| Sides          | BUY and SELL                                                    |
| CLI            | `typer` + `rich` — coloured output, tables, interactive menu    |
| Logging        | Rotating file handler (`logs/trading_bot.log`) + console        |
| Validation     | Inline with descriptive error messages before any API call      |
| Error handling | API errors, network timeouts, invalid input                     |
| Dry-run        | `--dry-run` flag to validate without hitting the API            |

---

## Project Structure

```
trading_bot/
├── bot/
│   ├── __init__.py          # Package exports
│   ├── client.py            # Signed REST client (HMAC-SHA256)
│   ├── orders.py            # Order placement logic & OrderResult dataclass
│   ├── validators.py        # Input validation helpers
│   └── logging_config.py   # Rotating file + console logging setup
├── cli.py                   # CLI entry point (typer)
├── logs/
│   ├── market_order.log     # Sample MARKET order log
│   └── limit_order.log      # Sample LIMIT order log
├── .env.example             # Environment variable template
├── requirements.txt
└── README.md
```

---

## Setup

### 1. Prerequisites

- Python 3.9+
- A free [Binance Futures Testnet](https://testnet.binancefuture.com) account

### 2. Get Testnet API Credentials

1. Go to [https://testnet.binancefuture.com](https://testnet.binancefuture.com)
2. Log in / register
3. Navigate to **Account → API Management**
4. Click **Generate Key** — copy the API Key and Secret

### 3. Install Dependencies

```bash
# Create a virtual environment (recommended)
python -m venv .venv
source .venv/bin/activate        # Windows: .venv\Scripts\activate

pip install -r requirements.txt
```

### 4. Configure Credentials

```bash
cp .env.example .env
# Edit .env and fill in your keys:
# BINANCE_API_KEY=xxxxx
# BINANCE_API_SECRET=xxxxx
```

Alternatively, export them as shell variables:

```bash
export BINANCE_API_KEY=xxxxx
export BINANCE_API_SECRET=xxxxx
```

---

## Usage

All commands are run from the `trading_bot/` directory.

### Check Connectivity

```bash
python cli.py ping
```

### Place a MARKET Order

```bash
# BUY 0.001 BTC at market price
python cli.py place-order --symbol BTCUSDT --side BUY --type MARKET --quantity 0.001

# SELL 0.001 BTC at market price
python cli.py place-order --symbol BTCUSDT --side SELL --type MARKET --quantity 0.001
```

### Place a LIMIT Order

```bash
# SELL 0.001 BTC when price reaches 99,500
python cli.py place-order \
  --symbol BTCUSDT \
  --side SELL \
  --type LIMIT \
  --quantity 0.001 \
  --price 99500

# BUY with IOC time-in-force
python cli.py place-order --symbol ETHUSDT --side BUY --type LIMIT \
  --quantity 0.01 --price 3200 --tif IOC
```

### Place a STOP_MARKET Order *(bonus)*

```bash
# Trigger a market SELL if BTC drops below 90,000
python cli.py place-order \
  --symbol BTCUSDT \
  --side SELL \
  --type STOP_MARKET \
  --quantity 0.001 \
  --stop-price 90000
```

### Place a Stop-Limit (STOP) Order *(bonus)*

```bash
# Trigger a limit SELL at 89,500 once price hits 90,000
python cli.py place-order \
  --symbol BTCUSDT \
  --side SELL \
  --type STOP \
  --quantity 0.001 \
  --price 89500 \
  --stop-price 90000
```

### View Account Balances

```bash
python cli.py account
```

### Interactive Menu *(bonus enhanced UX)*

```bash
python cli.py menu
```

Walks you through symbol, side, type, quantity and price prompts, shows a summary table, and asks for confirmation before submitting.

### Dry-Run Mode

Validate inputs and preview the request without sending anything to the API:

```bash
python cli.py place-order --symbol BTCUSDT --side BUY --type LIMIT \
  --quantity 0.001 --price 95000 --dry-run
```

### Help

```bash
python cli.py --help
python cli.py place-order --help
```

---

## Logs

All activity is written to `logs/trading_bot.log` (rotating, 5 MB × 3 backups).

Sample log entries for a MARKET order:

```
2025-01-15 10:22:14 | INFO     | bot.orders | Placing order  | symbol=BTCUSDT side=BUY type=MARKET qty=0.001 price=— stopPrice=—
2025-01-15 10:22:15 | INFO     | bot.orders | Order accepted | orderId=4751832910 status=FILLED executedQty=0.001 avgPrice=97842.50
```

See `logs/market_order.log` and `logs/limit_order.log` for full examples.

---

## Supported Order Types

| Type          | Required Params                           | Notes                                |
|---------------|-------------------------------------------|--------------------------------------|
| `MARKET`      | symbol, side, quantity                    | Filled immediately at best price     |
| `LIMIT`       | symbol, side, quantity, price             | Resting order; default TIF = GTC     |
| `STOP_MARKET` | symbol, side, quantity, stop-price        | Market order triggered at stop price |
| `STOP`        | symbol, side, quantity, price, stop-price | Limit order triggered at stop price  |

---

## Assumptions

- All orders use the **default position mode** (One-Way / BOTH side). Hedge mode is not supported.
- Quantity and price precision must match the symbol's trading rules (see Binance exchange info). If precision is wrong, the API will return error `-1111`.
- The `recvWindow` is set to 5,000 ms. If your system clock is significantly out of sync, increase this or sync your clock.
- Testnet balances are virtual and reset periodically by Binance.

---

## Environment Variables

| Variable             | Required       | Default | Description                                       |
|----------------------|----------------|---------|---------------------------------------------------|
| `BINANCE_API_KEY`    | ✅             | —       | Testnet API key                                   |
| `BINANCE_API_SECRET` | ✅             | —       | Testnet API secret                                |
| `LOG_LEVEL`          | ❌             | `INFO`  | Logging verbosity: DEBUG / INFO / WARNING / ERROR |
# Trading-Bot
