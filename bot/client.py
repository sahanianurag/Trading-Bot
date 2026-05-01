"""
Binance Futures Testnet REST client.
Handles request signing, sending, and raw response parsing.
"""

import hashlib
import hmac
import time
import logging
from urllib.parse import urlencode

import httpx

logger = logging.getLogger("trading_bot.client")

TESTNET_BASE_URL = "https://testnet.binancefuture.com"


class BinanceClientError(Exception):
    """Raised when the Binance API returns an error response."""

    def __init__(self, code: int, msg: str):
        self.code = code
        self.msg = msg
        super().__init__(f"Binance API error {code}: {msg}")


class BinanceFuturesClient:
    """
    Thin wrapper around the Binance USDT-M Futures REST API (testnet).

    Responsibilities
    ----------------
    - Sign requests with HMAC-SHA256
    - Attach API key header
    - Log every outgoing request and incoming response
    - Raise BinanceClientError for API-level errors
    - Propagate httpx exceptions for network-level failures
    """

    def __init__(self, api_key: str, api_secret: str, base_url: str = TESTNET_BASE_URL):
        self.api_key = api_key
        self.api_secret = api_secret.encode()
        self.base_url = base_url.rstrip("/")
        self._http = httpx.Client(timeout=10.0)

    # ------------------------------------------------------------------
    # Private helpers
    # ------------------------------------------------------------------

    def _sign(self, params: dict) -> str:
        query = urlencode(params)
        signature = hmac.new(self.api_secret, query.encode(), hashlib.sha256).hexdigest()
        return signature

    def _headers(self) -> dict:
        return {"X-MBX-APIKEY": self.api_key}

    def _timestamp(self) -> int:
        return int(time.time() * 1000)

    # ------------------------------------------------------------------
    # Public request methods
    # ------------------------------------------------------------------

    def get(self, path: str, params: dict | None = None, signed: bool = False) -> dict:
        params = params or {}
        if signed:
            params["timestamp"] = self._timestamp()
            params["signature"] = self._sign(params)

        url = self.base_url + path
        logger.debug("GET %s  params=%s", url, params)

        resp = self._http.get(url, params=params, headers=self._headers())
        return self._handle(resp)

    def post(self, path: str, params: dict | None = None) -> dict:
        params = params or {}
        params["timestamp"] = self._timestamp()
        params["signature"] = self._sign(params)

        url = self.base_url + path
        logger.debug("POST %s  params=%s", url, params)

        resp = self._http.post(url, params=params, headers=self._headers())
        return self._handle(resp)

    # ------------------------------------------------------------------
    # Response handler
    # ------------------------------------------------------------------

    def _handle(self, resp: httpx.Response) -> dict:
        logger.debug("Response status=%s body=%s", resp.status_code, resp.text[:500])

        try:
            data = resp.json()
        except Exception:
            resp.raise_for_status()
            raise

        if isinstance(data, dict) and "code" in data and data["code"] != 200:
            # Binance uses negative codes for errors (e.g. -1121)
            if data["code"] < 0:
                raise BinanceClientError(data["code"], data.get("msg", "unknown error"))

        resp.raise_for_status()
        return data

    def close(self):
        self._http.close()

    # Context manager support
    def __enter__(self):
        return self

    def __exit__(self, *_):
        self.close()
