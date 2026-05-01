"""
Order placement logic – sits between the CLI and the raw HTTP client.
NOTE: As of Binance API change on 2025-12-09, conditional orders
(STOP_MARKET, TAKE_PROFIT_MARKET, etc.) must use /fapi/v1/algoOrder.
"""

import logging
from dataclasses import dataclass, field
from typing import Optional

from bot.client import BinanceFuturesClient

logger = logging.getLogger("trading_bot.orders")

ORDER_ENDPOINT = "/fapi/v1/order"
ALGO_ORDER_ENDPOINT = "/fapi/v1/algoOrder"


@dataclass
class OrderResult:
    success: bool
    order_id: Optional[int] = None
    client_order_id: Optional[str] = None
    symbol: Optional[str] = None
    side: Optional[str] = None
    order_type: Optional[str] = None
    status: Optional[str] = None
    executed_qty: Optional[str] = None
    avg_price: Optional[str] = None
    price: Optional[str] = None
    orig_qty: Optional[str] = None
    raw: dict = field(default_factory=dict)
    error: Optional[str] = None


def _parse_result(data: dict) -> OrderResult:
    inner = data.get("data", data)
    return OrderResult(
        success=True,
        order_id=inner.get("algoId") or inner.get("orderId"),
        client_order_id=inner.get("clientAlgoId") or inner.get("clientOrderId"),
        symbol=inner.get("symbol"),
        side=inner.get("side"),
        order_type=inner.get("type") or inner.get("algoType"),
        status=inner.get("status", "NEW"),
        executed_qty=inner.get("executedQty", "0"),
        avg_price=inner.get("avgPrice", "0"),
        price=inner.get("price", "0"),
        orig_qty=inner.get("origQty") or inner.get("quantity"),
        raw=data,
    )


def place_market_order(client, symbol, side, quantity):
    params = {"symbol": symbol, "side": side, "type": "MARKET", "quantity": quantity}
    logger.info("Placing MARKET order | symbol=%s side=%s quantity=%s", symbol, side, quantity)
    try:
        data = client.post(ORDER_ENDPOINT, params)
        result = _parse_result(data)
        logger.info("MARKET order accepted | orderId=%s status=%s executedQty=%s avgPrice=%s",
            result.order_id, result.status, result.executed_qty, result.avg_price)
        return result
    except Exception as exc:
        logger.error("MARKET order failed | %s", exc)
        return OrderResult(success=False, error=str(exc))


def place_limit_order(client, symbol, side, quantity, price, time_in_force="GTC"):
    params = {"symbol": symbol, "side": side, "type": "LIMIT", "quantity": quantity,
              "price": price, "timeInForce": time_in_force}
    logger.info("Placing LIMIT order | symbol=%s side=%s quantity=%s price=%s tif=%s",
        symbol, side, quantity, price, time_in_force)
    try:
        data = client.post(ORDER_ENDPOINT, params)
        result = _parse_result(data)
        logger.info("LIMIT order accepted | orderId=%s status=%s", result.order_id, result.status)
        return result
    except Exception as exc:
        logger.error("LIMIT order failed | %s", exc)
        return OrderResult(success=False, error=str(exc))

def place_stop_market_order(client, symbol, side, quantity, stop_price):
    params = {
        "symbol": symbol,
        "side": side,
        "type": "STOP_MARKET",
        "algoType": "CONDITIONAL",
        "orderType": "STOP_MARKET",
        "quantity": quantity,
        "triggerPrice": stop_price,
        "stopPrice": stop_price,
        "workingType": "CONTRACT_PRICE",
    }
    logger.info("Placing STOP_MARKET order (algoOrder) | symbol=%s side=%s quantity=%s stopPrice=%s",
        symbol, side, quantity, stop_price)
    try:
        data = client.post(ALGO_ORDER_ENDPOINT, params)
        result = _parse_result(data)
        logger.info("STOP_MARKET order accepted | algoId=%s status=%s", result.order_id, result.status)
        return result
    except Exception as exc:
        logger.error("STOP_MARKET (algoOrder) failed | %s", exc)
        return OrderResult(success=False, error=str(exc))