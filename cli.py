#!/usr/bin/env python3
"""
cli.py – Command-line entry point for the Binance Futures Testnet trading bot.

Usage examples
--------------
# Market BUY
python cli.py --api-key KEY --api-secret SECRET \
    --symbol BTCUSDT --side BUY --type MARKET --quantity 0.001

# Limit SELL
python cli.py --api-key KEY --api-secret SECRET \
    --symbol BTCUSDT --side SELL --type LIMIT --quantity 0.001 --price 100000

# Stop-Market BUY (bonus type)
python cli.py --api-key KEY --api-secret SECRET \
    --symbol BTCUSDT --side BUY --type STOP_MARKET --quantity 0.001 --stop-price 95000

# Use env vars instead of flags (recommended)
export BINANCE_API_KEY=...
export BINANCE_API_SECRET=...
python cli.py --symbol BTCUSDT --side BUY --type MARKET --quantity 0.001
"""

import argparse
import os
import sys
import logging
from pathlib import Path

# Auto-load .env file if it exists
_env_path = Path(__file__).parent / ".env"
if _env_path.exists():
    for line in _env_path.read_text().splitlines():
        line = line.strip()
        if line and not line.startswith("#") and "=" in line:
            k, v = line.split("=", 1)
            os.environ.setdefault(k.strip(), v.strip())

from bot.logging_config import setup_logging
from bot.client import BinanceFuturesClient, BinanceClientError
from bot.validators import (
    validate_symbol,
    validate_side,
    validate_order_type,
    validate_quantity,
    validate_price,
    validate_stop_price,
)
from bot.orders import (
    place_market_order,
    place_limit_order,
    place_stop_market_order,
    OrderResult,
)

logger = logging.getLogger("trading_bot.cli")


# ---------------------------------------------------------------------------
# Output helpers
# ---------------------------------------------------------------------------

def print_request_summary(args: argparse.Namespace) -> None:
    print("\n" + "=" * 55)
    print("  ORDER REQUEST SUMMARY")
    print("=" * 55)
    print(f"  Symbol     : {args.symbol}")
    print(f"  Side       : {args.side}")
    print(f"  Type       : {args.type}")
    print(f"  Quantity   : {args.quantity}")
    if args.price:
        print(f"  Price      : {args.price}")
    if args.stop_price:
        print(f"  Stop Price : {args.stop_price}")
    if args.tif:
        print(f"  TIF        : {args.tif}")
    print("=" * 55 + "\n")


def print_order_result(result: OrderResult) -> None:
    if result.success:
        print("\n" + "=" * 55)
        print("  ORDER RESPONSE")
        print("=" * 55)
        print(f"  Order ID         : {result.order_id}")
        print(f"  Client Order ID  : {result.client_order_id}")
        print(f"  Symbol           : {result.symbol}")
        print(f"  Side             : {result.side}")
        print(f"  Type             : {result.order_type}")
        print(f"  Status           : {result.status}")
        print(f"  Orig Qty         : {result.orig_qty}")
        print(f"  Executed Qty     : {result.executed_qty}")
        if result.avg_price:
            print(f"  Avg Price        : {result.avg_price}")
        if result.price and result.price != "0":
            print(f"  Limit Price      : {result.price}")
        print("=" * 55)
        print("  ✅  Order placed successfully!")
        print("=" * 55 + "\n")
    else:
        print("\n" + "=" * 55)
        print("  ❌  ORDER FAILED")
        print("=" * 55)
        print(f"  Error: {result.error}")
        print("=" * 55 + "\n")


# ---------------------------------------------------------------------------
# Argument parsing
# ---------------------------------------------------------------------------

def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="trading_bot",
        description="Place orders on Binance USDT-M Futures Testnet",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog=__doc__,
    )

    # Credentials (fall back to env vars)
    parser.add_argument(
        "--api-key",
        default=os.getenv("BINANCE_API_KEY"),
        help="Binance Testnet API key (or set BINANCE_API_KEY env var)",
    )
    parser.add_argument(
        "--api-secret",
        default=os.getenv("BINANCE_API_SECRET"),
        help="Binance Testnet API secret (or set BINANCE_API_SECRET env var)",
    )

    # Order parameters
    parser.add_argument("--symbol", required=True, help="Trading pair, e.g. BTCUSDT")
    parser.add_argument(
        "--side", required=True, choices=["BUY", "SELL"], help="Order side"
    )
    parser.add_argument(
        "--type",
        required=True,
        choices=["MARKET", "LIMIT", "STOP_MARKET"],
        dest="type",
        help="Order type",
    )
    parser.add_argument("--quantity", required=True, help="Order quantity")
    parser.add_argument("--price", default=None, help="Limit price (required for LIMIT)")
    parser.add_argument(
        "--stop-price", default=None, dest="stop_price",
        help="Stop trigger price (required for STOP_MARKET)",
    )
    parser.add_argument(
        "--tif",
        default="GTC",
        choices=["GTC", "IOC", "FOK"],
        help="Time-in-force for LIMIT orders (default: GTC)",
    )
    parser.add_argument(
        "--base-url",
        default="https://demo-fapi.binance.com",
        help="Binance Futures base URL",
    )
    parser.add_argument(
        "--log-dir", default="logs", help="Directory for log files (default: logs/)"
    )

    return parser


# ---------------------------------------------------------------------------
# Validation
# ---------------------------------------------------------------------------

def validate_args(args: argparse.Namespace) -> None:
    """Validate all CLI arguments; exits with error message on failure."""
    errors = []

    if not args.api_key:
        errors.append("API key is required (--api-key or BINANCE_API_KEY env var).")
    if not args.api_secret:
        errors.append("API secret is required (--api-secret or BINANCE_API_SECRET env var).")

    try:
        args.symbol = validate_symbol(args.symbol)
    except ValueError as e:
        errors.append(str(e))

    try:
        args.side = validate_side(args.side)
    except ValueError as e:
        errors.append(str(e))

    try:
        args.type = validate_order_type(args.type)
    except ValueError as e:
        errors.append(str(e))

    try:
        args.quantity = validate_quantity(args.quantity)
    except ValueError as e:
        errors.append(str(e))

    if args.type == "LIMIT":
        if not args.price:
            errors.append("--price is required for LIMIT orders.")
        else:
            try:
                args.price = validate_price(args.price)
            except ValueError as e:
                errors.append(str(e))

    if args.type == "STOP_MARKET":
        if not args.stop_price:
            errors.append("--stop-price is required for STOP_MARKET orders.")
        else:
            try:
                args.stop_price = validate_stop_price(args.stop_price)
            except ValueError as e:
                errors.append(str(e))

    if errors:
        for err in errors:
            print(f"  Validation error: {err}", file=sys.stderr)
        sys.exit(1)


# ---------------------------------------------------------------------------
# Main
# ---------------------------------------------------------------------------

def main() -> None:
    parser = build_parser()
    args = parser.parse_args()

    # Boot logging before anything else
    setup_logging(log_dir=args.log_dir)
    logger.info("Trading bot started | order_type=%s symbol=%s", args.type, args.symbol)

    # Validate inputs
    validate_args(args)

    # Show what we're about to do
    print_request_summary(args)

    # Execute
    try:
        with BinanceFuturesClient(args.api_key, args.api_secret, args.base_url) as client:
            if args.type == "MARKET":
                result = place_market_order(client, args.symbol, args.side, args.quantity)
            elif args.type == "LIMIT":
                result = place_limit_order(
                    client, args.symbol, args.side, args.quantity, args.price, args.tif
                )
            elif args.type == "STOP_MARKET":
                result = place_stop_market_order(
                    client, args.symbol, args.side, args.quantity, args.stop_price
                )
            else:
                logger.error("Unhandled order type: %s", args.type)
                sys.exit(1)

    except BinanceClientError as e:
        logger.error("Binance API error: code=%s msg=%s", e.code, e.msg)
        print(f"\n  ❌  Binance API Error [{e.code}]: {e.msg}\n", file=sys.stderr)
        sys.exit(1)
    except Exception as e:
        logger.exception("Unexpected error: %s", e)
        print(f"\n  ❌  Unexpected error: {e}\n", file=sys.stderr)
        sys.exit(1)

    print_order_result(result)
    sys.exit(0 if result.success else 1)


if __name__ == "__main__":
    main()
