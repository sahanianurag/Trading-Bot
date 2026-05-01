"""
Input validation for order parameters.
All functions raise ValueError with a descriptive message on failure.
"""

from decimal import Decimal, InvalidOperation

VALID_SIDES = {"BUY", "SELL"}
VALID_ORDER_TYPES = {"MARKET", "LIMIT", "STOP_MARKET"}


def validate_symbol(symbol: str) -> str:
    s = symbol.strip().upper()
    if not s:
        raise ValueError("Symbol must not be empty.")
    if not s.isalnum():
        raise ValueError(f"Symbol '{s}' contains invalid characters. Example: BTCUSDT")
    return s


def validate_side(side: str) -> str:
    s = side.strip().upper()
    if s not in VALID_SIDES:
        raise ValueError(f"Side must be one of {VALID_SIDES}, got '{side}'.")
    return s


def validate_order_type(order_type: str) -> str:
    t = order_type.strip().upper()
    if t not in VALID_ORDER_TYPES:
        raise ValueError(f"Order type must be one of {VALID_ORDER_TYPES}, got '{order_type}'.")
    return t


def validate_quantity(quantity: str) -> str:
    try:
        q = Decimal(quantity)
    except InvalidOperation:
        raise ValueError(f"Quantity '{quantity}' is not a valid number.")
    if q <= 0:
        raise ValueError(f"Quantity must be > 0, got {q}.")
    # Return as string to preserve precision
    return str(q)


def validate_price(price: str) -> str:
    try:
        p = Decimal(price)
    except InvalidOperation:
        raise ValueError(f"Price '{price}' is not a valid number.")
    if p <= 0:
        raise ValueError(f"Price must be > 0, got {p}.")
    return str(p)


def validate_stop_price(stop_price: str) -> str:
    """Alias of validate_price used for stop orders to keep intent clear."""
    try:
        p = Decimal(stop_price)
    except InvalidOperation:
        raise ValueError(f"Stop price '{stop_price}' is not a valid number.")
    if p <= 0:
        raise ValueError(f"Stop price must be > 0, got {p}.")
    return str(p)
