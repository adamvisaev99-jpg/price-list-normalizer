"""Command-line interface for Price List Normalizer."""

from __future__ import annotations

import argparse
from decimal import Decimal
import sys
from typing import Sequence

from . import __version__
from .cleaner import NormalizationConfig, normalize_rows
from .io_utils import read_rows, write_rows


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="price-normalizer",
        description=(
            "Clean, deduplicate, and normalize supplier CSV and Excel (.xlsx) price lists."
        ),
    )
    parser.add_argument("input", help="Path to input .csv or .xlsx price list file")
    parser.add_argument("output", help="Path to output .csv or .xlsx file")
    parser.add_argument("--sheet", default=None, help="Excel sheet name (defaults to active sheet)")
    parser.add_argument("--sku-col", default="sku", help="Column name for SKU (default: sku)")
    parser.add_argument("--name-col", default="name", help="Column name for product name (default: name)")
    parser.add_argument("--price-col", default="price", help="Column name for price (default: price)")
    parser.add_argument(
        "--currency-col",
        default="currency",
        help="Column name for currency (default: currency)",
    )
    parser.add_argument(
        "--default-currency",
        default="USD",
        help="Fallback currency code when missing (default: USD)",
    )
    parser.add_argument(
        "--dedup-by",
        choices=("sku", "name"),
        default="sku",
        help="Field used to detect duplicate rows (default: sku)",
    )
    parser.add_argument(
        "--keep",
        choices=("lowest_price", "highest_price", "first", "last"),
        default="lowest_price",
        help="Strategy for resolving duplicate entries (default: lowest_price)",
    )
    parser.add_argument(
        "--min-price",
        type=Decimal,
        default=Decimal("0.01"),
        help="Minimum valid price threshold (default: 0.01)",
    )
    parser.add_argument(
        "--precision",
        type=int,
        default=2,
        help="Decimal places for normalized prices (default: 2)",
    )
    parser.add_argument(
        "--keep-invalid-prices",
        action="store_true",
        help="Keep rows with missing or invalid prices instead of dropping them",
    )
    parser.add_argument(
        "--version",
        action="version",
        version=f"%(prog)s {__version__}",
    )
    return parser


def main(argv: Sequence[str] | None = None) -> int:
    parser = build_parser()
    args = parser.parse_args(argv)

    config = NormalizationConfig(
        sku_column=args.sku_col,
        name_column=args.name_col,
        price_column=args.price_col,
        currency_column=args.currency_col,
        default_currency=args.default_currency,
        deduplicate_by=args.dedup_by,
        keep_duplicate=args.keep,
        drop_invalid_prices=not args.keep_invalid_prices,
        min_price=args.min_price,
        price_precision=args.precision,
    )

    try:
        raw_rows = read_rows(args.input, sheet_name=args.sheet)
        normalized_rows, report = normalize_rows(raw_rows, config=config)
        write_rows(normalized_rows, args.output)
    except (FileNotFoundError, ValueError) as exc:
        print(f"Error: {exc}", file=sys.stderr)
        return 1

    print(
        f"Processed {report.total_input_rows} rows -> {report.valid_output_rows} saved "
        f"(empty: {report.dropped_empty_rows}, invalid price: {report.dropped_invalid_price_rows}, "
        f"duplicates removed: {report.duplicates_removed})."
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
