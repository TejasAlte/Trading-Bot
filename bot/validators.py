"""
validators.py
-------------
Input validation helpers for order parameters.
All validators raise ValueError with a descriptive message on failure.
"""

from __future__ import annotations
from typing import Optional

VALID_SIDES = {"BUY", "SELL"}
VALID_ORDER_TYPES = {"MARKET", "LIMIT", "STOP_MARKET", "STOP"}


def validate_symbol(symbol: str) -> str:
    """Return uppercased symbol or raise ValueError."""
    s = symbol.strip().upper()
    if not s:
        raise ValueError("Symbol must not be empty.")
    if not s.isalnum():
        raise ValueError(f"Symbol '{s}' must be alphanumeric (e.g. BTCUSDT).")
    return s


def validate_side(side: str) -> str:
    """Return uppercased side or raise ValueError."""
    s = side.strip().upper()
    if s not in VALID_SIDES:
        raise ValueError(
            f"Side '{s}' is not valid. Choose from: {', '.join(sorted(VALID_SIDES))}."
        )
    return s


def validate_order_type(order_type: str) -> str:
    """Return uppercased order type or raise ValueError."""
    t = order_type.strip().upper()
    if t not in VALID_ORDER_TYPES:
        raise ValueError(
            f"Order type '{t}' is not valid. "
            f"Choose from: {', '.join(sorted(VALID_ORDER_TYPES))}."
        )
    return t


def validate_quantity(quantity: float) -> float:
    """Ensure quantity is a positive number."""
    if quantity <= 0:
        raise ValueError(f"Quantity must be positive, got {quantity}.")
    return quantity


def validate_price(price: Optional[float], order_type: str) -> Optional[float]:
    """
    Price is required for LIMIT and STOP orders.
    For MARKET / STOP_MARKET it must be None (or is ignored).
    """
    if order_type in {"LIMIT", "STOP"}:
        if price is None:
            raise ValueError(f"Price is required for {order_type} orders.")
        if price <= 0:
            raise ValueError(f"Price must be positive, got {price}.")
    return price


def validate_stop_price(stop_price: Optional[float], order_type: str) -> Optional[float]:
    """stop_price is required for STOP and STOP_MARKET orders."""
    if order_type in {"STOP", "STOP_MARKET"}:
        if stop_price is None:
            raise ValueError(f"--stop-price is required for {order_type} orders.")
        if stop_price <= 0:
            raise ValueError(f"Stop price must be positive, got {stop_price}.")
    return stop_price


def validate_all(
    symbol: str,
    side: str,
    order_type: str,
    quantity: float,
    price: Optional[float] = None,
    stop_price: Optional[float] = None,
) -> dict:
    """
    Run all validators and return a clean parameter dict.
    Raises ValueError with a descriptive message on any failure.
    """
    return {
        "symbol": validate_symbol(symbol),
        "side": validate_side(side),
        "order_type": validate_order_type(order_type),
        "quantity": validate_quantity(quantity),
        "price": validate_price(price, order_type.strip().upper()),
        "stop_price": validate_stop_price(stop_price, order_type.strip().upper()),
    }
