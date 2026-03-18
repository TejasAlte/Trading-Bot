#!/usr/bin/env python3
"""
cli.py
------
Enhanced CLI entry point for the Binance Futures Testnet trading bot.

Usage examples
--------------
  # Place a MARKET BUY
  python cli.py place-order --symbol BTCUSDT --side BUY --type MARKET --quantity 0.001

  # Place a LIMIT SELL
  python cli.py place-order --symbol BTCUSDT --side SELL --type LIMIT --quantity 0.001 --price 95000

  # Place a STOP_MARKET SELL
  python cli.py place-order --symbol BTCUSDT --side SELL --type STOP_MARKET --quantity 0.001 --stop-price 90000

  # Place a STOP (Stop-Limit) SELL
  python cli.py place-order --symbol BTCUSDT --side SELL --type STOP --quantity 0.001 --price 89500 --stop-price 90000

  # Check account balance
  python cli.py account

  # Interactive menu
  python cli.py menu
"""

from __future__ import annotations

import os
import sys
from typing import Optional

import typer
from dotenv import load_dotenv
from rich import box
from rich.console import Console
from rich.panel import Panel
from rich.table import Table
from rich.text import Text

from bot import (
    BinanceAPIError,
    BinanceFuturesClient,
    OrderManager,
    OrderResult,
    setup_logging,
    validate_all,
)

# ── Initialise ────────────────────────────────────────────────────────────────
load_dotenv()
setup_logging(log_level=os.getenv("LOG_LEVEL", "INFO"))

app = typer.Typer(
    name="trading-bot",
    help="Binance Futures Testnet trading bot",
    add_completion=False,
    pretty_exceptions_show_locals=False,
)
console = Console()


# ── Helpers ───────────────────────────────────────────────────────────────────

def _get_client() -> BinanceFuturesClient:
    api_key = os.getenv("BINANCE_API_KEY", "")
    api_secret = os.getenv("BINANCE_API_SECRET", "")

    if not api_key or not api_secret:
        console.print(
            "[bold red]ERROR:[/bold red] BINANCE_API_KEY and BINANCE_API_SECRET "
            "must be set in your environment or .env file."
        )
        raise typer.Exit(code=1)

    return BinanceFuturesClient(api_key=api_key, api_secret=api_secret)


def _print_order_request(params: dict) -> None:
    table = Table(title="Order Request", box=box.ROUNDED, show_header=False)
    table.add_column("Field", style="cyan")
    table.add_column("Value", style="white")
    for k, v in params.items():
        if v is not None:
            table.add_row(k.upper(), str(v))
    console.print(table)


def _print_order_result(result: OrderResult) -> None:
    if result.success:
        table = Table(title="Order Response", box=box.ROUNDED, show_header=False)
        table.add_column("Field", style="cyan")
        table.add_column("Value", style="bright_green")

        rows = [
            ("Order ID", result.order_id),
            ("Client Order ID", result.client_order_id),
            ("Symbol", result.symbol),
            ("Side", result.side),
            ("Type", result.order_type),
            ("Status", result.status),
            ("Price", result.price),
            ("Avg Price", result.avg_price),
            ("Orig Qty", result.orig_qty),
            ("Executed Qty", result.executed_qty),
        ]
        for label, value in rows:
            if value not in (None, "", "0", "0.00000000"):
                table.add_row(label, str(value))

        console.print(table)
        console.print(
            Panel(
                Text("✅  Order placed successfully!", style="bold green", justify="center"),
                box=box.ROUNDED,
            )
        )
    else:
        console.print(
            Panel(
                f"[bold red]❌  Order failed:[/bold red] {result.error}",
                title="Error",
                box=box.ROUNDED,
                border_style="red",
            )
        )


# ── Commands ──────────────────────────────────────────────────────────────────

@app.command("place-order")
def place_order(
    symbol: str = typer.Option(..., "--symbol", "-s", help="Trading pair, e.g. BTCUSDT"),
    side: str = typer.Option(..., "--side", help="BUY or SELL"),
    order_type: str = typer.Option(..., "--type", "-t", help="MARKET | LIMIT | STOP_MARKET | STOP"),
    quantity: float = typer.Option(..., "--quantity", "-q", help="Order size in base asset"),
    price: Optional[float] = typer.Option(None, "--price", "-p", help="Limit price (required for LIMIT / STOP)"),
    stop_price: Optional[float] = typer.Option(None, "--stop-price", help="Stop trigger price (required for STOP_MARKET / STOP)"),
    time_in_force: str = typer.Option("GTC", "--tif", help="Time-in-force: GTC | IOC | FOK (LIMIT only)"),
    dry_run: bool = typer.Option(False, "--dry-run", help="Validate inputs and print request without sending"),
) -> None:
    """Place a new Futures order on Binance Testnet."""

    # ── Validate ──────────────────────────────────────────────────────────────
    try:
        validated = validate_all(
            symbol=symbol,
            side=side,
            order_type=order_type,
            quantity=quantity,
            price=price,
            stop_price=stop_price,
        )
    except ValueError as exc:
        console.print(f"[bold red]Validation error:[/bold red] {exc}")
        raise typer.Exit(code=1)

    request_summary = {
        "Symbol": validated["symbol"],
        "Side": validated["side"],
        "Type": validated["order_type"],
        "Quantity": validated["quantity"],
        "Price": validated["price"],
        "Stop Price": validated["stop_price"],
        "Time-In-Force": time_in_force if validated["order_type"] in {"LIMIT", "STOP"} else None,
    }

    _print_order_request(request_summary)

    if dry_run:
        console.print("[yellow]--dry-run enabled: skipping API call.[/yellow]")
        raise typer.Exit()

    # ── Send ──────────────────────────────────────────────────────────────────
    client = _get_client()
    manager = OrderManager(client)

    try:
        result = manager.dispatch(
            symbol=validated["symbol"],
            side=validated["side"],
            order_type=validated["order_type"],
            quantity=validated["quantity"],
            price=validated["price"],
            stop_price=validated["stop_price"],
            time_in_force=time_in_force,
        )
    except BinanceAPIError as exc:
        console.print(f"[bold red]API Error {exc.code}:[/bold red] {exc.message}")
        raise typer.Exit(code=1)
    except Exception as exc:
        console.print(f"[bold red]Unexpected error:[/bold red] {exc}")
        raise typer.Exit(code=1)

    _print_order_result(result)


@app.command("account")
def account_info() -> None:
    """Display account balances and margin info."""
    client = _get_client()
    try:
        data = client.get_account()
    except BinanceAPIError as exc:
        console.print(f"[bold red]API Error {exc.code}:[/bold red] {exc.message}")
        raise typer.Exit(code=1)

    table = Table(title="Account Balances (non-zero)", box=box.ROUNDED)
    table.add_column("Asset", style="cyan")
    table.add_column("Wallet Balance", style="white")
    table.add_column("Available Balance", style="bright_green")
    table.add_column("Unrealised PnL", style="yellow")

    for asset in data.get("assets", []):
        wb = float(asset.get("walletBalance", 0))
        if wb == 0:
            continue
        table.add_row(
            asset.get("asset"),
            f"{wb:.4f}",
            f"{float(asset.get('availableBalance', 0)):.4f}",
            f"{float(asset.get('unrealizedProfit', 0)):.4f}",
        )

    console.print(table)


@app.command("menu")
def interactive_menu() -> None:
    """Interactive prompt-based order entry (bonus enhanced UX)."""
    console.print(
        Panel(
            "[bold cyan]Binance Futures Testnet – Interactive Order Menu[/bold cyan]",
            box=box.DOUBLE_EDGE,
        )
    )

    symbol = typer.prompt("Symbol (e.g. BTCUSDT)").strip().upper()
    side = typer.prompt("Side", default="BUY").strip().upper()

    console.print("Order types: [1] MARKET  [2] LIMIT  [3] STOP_MARKET  [4] STOP")
    type_map = {"1": "MARKET", "2": "LIMIT", "3": "STOP_MARKET", "4": "STOP"}
    choice = typer.prompt("Select order type (1-4)", default="1")
    order_type = type_map.get(choice, "MARKET")

    quantity = typer.prompt("Quantity", type=float)
    price = None
    stop_price = None

    if order_type in ("LIMIT", "STOP"):
        price = typer.prompt("Limit price", type=float)
    if order_type in ("STOP_MARKET", "STOP"):
        stop_price = typer.prompt("Stop trigger price", type=float)

    # Validate
    try:
        validated = validate_all(symbol, side, order_type, quantity, price, stop_price)
    except ValueError as exc:
        console.print(f"[bold red]Validation error:[/bold red] {exc}")
        raise typer.Exit(code=1)

    _print_order_request({
        "Symbol": validated["symbol"],
        "Side": validated["side"],
        "Type": validated["order_type"],
        "Quantity": validated["quantity"],
        "Price": validated["price"],
        "Stop Price": validated["stop_price"],
    })

    confirm = typer.confirm("Confirm and submit order?")
    if not confirm:
        console.print("[yellow]Order cancelled.[/yellow]")
        raise typer.Exit()

    client = _get_client()
    manager = OrderManager(client)
    result = manager.dispatch(**validated)
    _print_order_result(result)


@app.command("ping")
def ping() -> None:
    """Check connectivity to Binance Futures Testnet."""
    client = _get_client()
    if client.ping():
        console.print("[bold green]✅  Testnet is reachable.[/bold green]")
    else:
        console.print("[bold red]❌  Cannot reach testnet.[/bold red]")
        raise typer.Exit(code=1)


if __name__ == "__main__":
    app()
