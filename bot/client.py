"""
client.py
---------
Low-level Binance Futures Testnet REST client.

Responsibilities:
  - HMAC-SHA256 request signing
  - Session management (keep-alive, API key header)
  - Raw HTTP dispatch (GET / POST / DELETE)
  - Logging every request and response at DEBUG level
  - Translating HTTP / API errors into descriptive exceptions
"""

from __future__ import annotations

import hashlib
import hmac
import logging
import time
from typing import Any, Dict, Optional
from urllib.parse import urlencode

import requests

logger = logging.getLogger(__name__)

TESTNET_BASE_URL = "https://testnet.binancefuture.com"


class BinanceAPIError(Exception):
    """Raised when the Binance API returns a non-200 response."""

    def __init__(self, code: int, message: str) -> None:
        self.code = code
        self.message = message
        super().__init__(f"Binance API error {code}: {message}")


class BinanceFuturesClient:
    """
    Thread-safe wrapper around the Binance USDT-M Futures REST API.

    Parameters
    ----------
    api_key : str
        Binance Futures Testnet API key.
    api_secret : str
        Binance Futures Testnet API secret.
    base_url : str
        Override the default testnet base URL (useful for prod switching).
    timeout : int
        HTTP request timeout in seconds.
    """

    def __init__(
        self,
        api_key: str,
        api_secret: str,
        base_url: str = TESTNET_BASE_URL,
        timeout: int = 10,
    ) -> None:
        if not api_key or not api_secret:
            raise ValueError("api_key and api_secret must not be empty.")

        self.api_key = api_key
        self._api_secret = api_secret.encode("utf-8")
        self.base_url = base_url.rstrip("/")
        self.timeout = timeout

        self._session = requests.Session()
        self._session.headers.update({"X-MBX-APIKEY": self.api_key})

    # ── Internal helpers ─────────────────────────────────────────────────────

    def _sign(self, params: Dict[str, Any]) -> str:
        query_string = urlencode(params)
        return hmac.new(
            self._api_secret,
            query_string.encode("utf-8"),
            hashlib.sha256,
        ).hexdigest()

    def _request(
        self,
        method: str,
        endpoint: str,
        params: Optional[Dict[str, Any]] = None,
        signed: bool = False,
    ) -> Dict[str, Any]:
        params = dict(params or {})

        if signed:
            params["timestamp"] = int(time.time() * 1000)
            params["recvWindow"] = 5000
            params["signature"] = self._sign(params)

        url = f"{self.base_url}{endpoint}"

        logger.debug(
            "→ %s %s  params=%s",
            method,
            url,
            {k: v for k, v in params.items() if k != "signature"},
        )

        try:
            if method == "GET":
                resp = self._session.get(url, params=params, timeout=self.timeout)
            elif method == "POST":
                resp = self._session.post(url, data=params, timeout=self.timeout)
            elif method == "DELETE":
                resp = self._session.delete(url, params=params, timeout=self.timeout)
            else:
                raise ValueError(f"Unsupported HTTP method: {method}")

            logger.debug("← %s %s", resp.status_code, resp.text[:400])

            data: Dict[str, Any] = resp.json()

            if not resp.ok:
                code = data.get("code", resp.status_code)
                msg = data.get("msg", resp.reason)
                logger.error("API error %s: %s", code, msg)
                raise BinanceAPIError(code, msg)

            return data

        except requests.exceptions.Timeout:
            logger.error("Request timed out: %s %s", method, url)
            raise
        except requests.exceptions.ConnectionError as exc:
            logger.error("Connection error: %s", exc)
            raise
        except requests.exceptions.RequestException as exc:
            logger.error("Request exception: %s", exc)
            raise

    # ── Public API methods ────────────────────────────────────────────────────

    def ping(self) -> bool:
        """Return True if the testnet is reachable."""
        try:
            self._request("GET", "/fapi/v1/ping")
            return True
        except Exception:
            return False

    def get_exchange_info(self) -> Dict[str, Any]:
        """Fetch symbol trading rules and filters."""
        return self._request("GET", "/fapi/v1/exchangeInfo")

    def get_account(self) -> Dict[str, Any]:
        """Fetch account balance and position info."""
        return self._request("GET", "/fapi/v2/account", signed=True)

    def place_order(self, **kwargs: Any) -> Dict[str, Any]:
        """
        Place a new order. kwargs map directly to Binance API parameters:
        symbol, side, type, quantity, price, stopPrice, timeInForce, etc.
        """
        return self._request("POST", "/fapi/v1/order", params=kwargs, signed=True)

    def cancel_order(self, symbol: str, order_id: int) -> Dict[str, Any]:
        """Cancel an open order by orderId."""
        return self._request(
            "DELETE",
            "/fapi/v1/order",
            params={"symbol": symbol, "orderId": order_id},
            signed=True,
        )

    def get_open_orders(self, symbol: Optional[str] = None) -> Dict[str, Any]:
        """List all open orders, optionally filtered by symbol."""
        params: Dict[str, Any] = {}
        if symbol:
            params["symbol"] = symbol
        return self._request("GET", "/fapi/v1/openOrders", params=params, signed=True)
