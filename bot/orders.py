"""
orders.py
---------
High-level order placement logic built on top of BinanceFuturesClient.

Supports:
  - MARKET orders
  - LIMIT orders  (requires price + timeInForce)
  - STOP_MARKET   (requires stopPrice)          ← bonus order type
  - STOP          (requires price + stopPrice)  ← bonus order type
"""

from __future__ import annotations

import logging
from dataclasses import dataclass, field
from typing import Any, Dict, Optional

from .client import BinanceFuturesClient

logger = logging.getLogger(__name__)

# Default time-in-force for LIMIT orders
DEFAULT_TIF = "GTC"  # Good Till Cancelled


@dataclass
class OrderResult:
    """Normalised view of a Binance order response."""

    success: bool
    order_id: Optional[int] = None
    client_order_id: Optional[str] = None
    symbol: Optional[str] = None
    side: Optional[str] = None
    order_type: Optional[str] = None
    status: Optional[str] = None
    price: Optional[str] = None
    avg_price: Optional[str] = None
    orig_qty: Optional[str] = None
    executed_qty: Optional[str] = None
    raw: Dict[str, Any] = field(default_factory=dict)
    error: Optional[str] = None

    @classmethod
    def from_response(cls, data: Dict[str, Any]) -> "OrderResult":
        return cls(
            success=True,
            order_id=data.get("orderId"),
            client_order_id=data.get("clientOrderId"),
            symbol=data.get("symbol"),
            side=data.get("side"),
            order_type=data.get("type"),
            status=data.get("status"),
            price=data.get("price"),
            avg_price=data.get("avgPrice"),
            orig_qty=data.get("origQty"),
            executed_qty=data.get("executedQty"),
            raw=data,
        )

    @classmethod
    def from_error(cls, error: str) -> "OrderResult":
        return cls(success=False, error=error)


class OrderManager:
    """
    Orchestrates order construction, logging, and placement.

    Parameters
    ----------
    client : BinanceFuturesClient
        Authenticated Binance Futures client instance.
    """

    def __init__(self, client: BinanceFuturesClient) -> None:
        self.client = client

    # ── Private helpers ───────────────────────────────────────────────────────

    def _log_request(self, params: Dict[str, Any]) -> None:
        logger.info(
            "Placing order | symbol=%s side=%s type=%s qty=%s price=%s stopPrice=%s",
            params.get("symbol"),
            params.get("side"),
            params.get("type"),
            params.get("quantity"),
            params.get("price", "—"),
            params.get("stopPrice", "—"),
        )

    def _log_result(self, result: OrderResult) -> None:
        if result.success:
            logger.info(
                "Order accepted | orderId=%s status=%s executedQty=%s avgPrice=%s",
                result.order_id,
                result.status,
                result.executed_qty,
                result.avg_price or "—",
            )
        else:
            logger.error("Order failed | error=%s", result.error)

    # ── Public order methods ──────────────────────────────────────────────────

    def place_market_order(
        self,
        symbol: str,
        side: str,
        quantity: float,
    ) -> OrderResult:
        """Place a MARKET order."""
        params: Dict[str, Any] = {
            "symbol": symbol,
            "side": side,
            "type": "MARKET",
            "quantity": quantity,
        }
        self._log_request(params)

        try:
            data = self.client.place_order(**params)
            result = OrderResult.from_response(data)
        except Exception as exc:
            result = OrderResult.from_error(str(exc))

        self._log_result(result)
        return result

    def place_limit_order(
        self,
        symbol: str,
        side: str,
        quantity: float,
        price: float,
        time_in_force: str = DEFAULT_TIF,
    ) -> OrderResult:
        """Place a LIMIT order."""
        params: Dict[str, Any] = {
            "symbol": symbol,
            "side": side,
            "type": "LIMIT",
            "quantity": quantity,
            "price": price,
            "timeInForce": time_in_force,
        }
        self._log_request(params)

        try:
            data = self.client.place_order(**params)
            result = OrderResult.from_response(data)
        except Exception as exc:
            result = OrderResult.from_error(str(exc))

        self._log_result(result)
        return result

    def place_stop_market_order(
        self,
        symbol: str,
        side: str,
        quantity: float,
        stop_price: float,
    ) -> OrderResult:
        """Place a STOP_MARKET order (bonus order type)."""
        params: Dict[str, Any] = {
            "symbol": symbol,
            "side": side,
            "type": "STOP_MARKET",
            "quantity": quantity,
            "stopPrice": stop_price,
        }
        self._log_request(params)

        try:
            data = self.client.place_order(**params)
            result = OrderResult.from_response(data)
        except Exception as exc:
            result = OrderResult.from_error(str(exc))

        self._log_result(result)
        return result

    def place_stop_limit_order(
        self,
        symbol: str,
        side: str,
        quantity: float,
        price: float,
        stop_price: float,
        time_in_force: str = DEFAULT_TIF,
    ) -> OrderResult:
        """Place a STOP (Stop-Limit) order (bonus order type)."""
        params: Dict[str, Any] = {
            "symbol": symbol,
            "side": side,
            "type": "STOP",
            "quantity": quantity,
            "price": price,
            "stopPrice": stop_price,
            "timeInForce": time_in_force,
        }
        self._log_request(params)

        try:
            data = self.client.place_order(**params)
            result = OrderResult.from_response(data)
        except Exception as exc:
            result = OrderResult.from_error(str(exc))

        self._log_result(result)
        return result

    def dispatch(
        self,
        symbol: str,
        side: str,
        order_type: str,
        quantity: float,
        price: Optional[float] = None,
        stop_price: Optional[float] = None,
        time_in_force: str = DEFAULT_TIF,
    ) -> OrderResult:
        """
        Dispatch any supported order type via a single unified entry point.

        Parameters
        ----------
        symbol       : Trading pair, e.g. 'BTCUSDT'
        side         : 'BUY' or 'SELL'
        order_type   : 'MARKET', 'LIMIT', 'STOP_MARKET', or 'STOP'
        quantity     : Order size in base asset
        price        : Required for LIMIT and STOP
        stop_price   : Required for STOP_MARKET and STOP
        time_in_force: Default 'GTC' (used for LIMIT / STOP)
        """
        ot = order_type.upper()

        if ot == "MARKET":
            return self.place_market_order(symbol, side, quantity)

        elif ot == "LIMIT":
            return self.place_limit_order(symbol, side, quantity, price, time_in_force)

        elif ot == "STOP_MARKET":
            return self.place_stop_market_order(symbol, side, quantity, stop_price)

        elif ot == "STOP":
            return self.place_stop_limit_order(
                symbol, side, quantity, price, stop_price, time_in_force
            )

        else:
            err = f"Unsupported order type: {order_type}"
            logger.error(err)
            return OrderResult.from_error(err)
