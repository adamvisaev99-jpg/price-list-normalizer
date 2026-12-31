"""Core normalization and deduplication logic for supplier price lists."""

from __future__ import annotations

from dataclasses import dataclass
from decimal import Decimal, InvalidOperation, ROUND_HALF_UP
import re
from typing import Any, Iterable


_WHITESPACE_RE = re.compile(r"\s+")
_PRICE_CLEAN_RE = re.compile(r"[^\d.,-]")


@dataclass(slots=True)
class NormalizationConfig:
    """Configuration options controlling how price list rows are normalized."""

    sku_column: str = "sku"
    name_column: str = "name"
    price_column: str = "price"
    currency_column: str | None = "currency"
    default_currency: str = "USD"
    deduplicate_by: str = "sku"
    keep_duplicate: str = "lowest_price"
    drop_invalid_prices: bool = True
    min_price: Decimal = Decimal("0.01")
    price_precision: int = 2


@dataclass(slots=True)
class NormalizationReport:
    """Summary statistics produced after normalizing a price list."""

    total_input_rows: int = 0
    valid_output_rows: int = 0
    dropped_empty_rows: int = 0
    dropped_invalid_price_rows: int = 0
    duplicates_removed: int = 0


def normalize_text(value: Any) -> str:
    """Collapse repeated whitespace and strip surrounding spaces."""
    if value is None:
        return ""
    text = str(value).replace("\u00a0", " ")
    return _WHITESPACE_RE.sub(" ", text).strip()


def normalize_sku(value: Any) -> str:
    """Normalize SKU identifiers to uppercase without stray whitespace."""
    return normalize_text(value).upper()


def parse_price(raw_value: Any, precision: int = 2) -> Decimal | None:
    """Parse messy price strings like '$1,250.50' or '1 250,50 RUB' into Decimal."""
    if raw_value is None or isinstance(raw_value, bool):
        return None

    quant = Decimal("1").scaleb(-precision)

    if isinstance(raw_value, Decimal):
        return raw_value.quantize(quant, rounding=ROUND_HALF_UP)

    if isinstance(raw_value, (int, float)):
        try:
            return Decimal(str(raw_value)).quantize(quant, rounding=ROUND_HALF_UP)
        except InvalidOperation:
            return None

    cleaned = _PRICE_CLEAN_RE.sub("", str(raw_value))
    if not cleaned or cleaned in {"-", ".", ","}:
        return None

    if "," in cleaned and "." in cleaned:
        if cleaned.rfind(",") > cleaned.rfind("."):
            cleaned = cleaned.replace(".", "").replace(",", ".")
        else:
            cleaned = cleaned.replace(",", "")
    elif "," in cleaned:
        if cleaned.count(",") > 1:
            cleaned = cleaned.replace(",", "")
        else:
            integer_part, decimal_part = cleaned.split(",", 1)
            if len(decimal_part) == 3 and integer_part not in {"", "0", "-0"}:
                cleaned = integer_part + decimal_part
            else:
                cleaned = f"{integer_part}.{decimal_part}"
    elif cleaned.count(".") > 1:
        cleaned = cleaned.replace(".", "")

    try:
        return Decimal(cleaned).quantize(quant, rounding=ROUND_HALF_UP)
    except InvalidOperation:
        return None


def _resolve_field(row: dict[str, Any], target_name: str) -> Any:
    """Case-insensitive lookup for a column in a raw row dictionary."""
    target_lower = target_name.strip().lower()
    for key, value in row.items():
        if key is not None and str(key).strip().lower() == target_lower:
            return value
    return None


def _should_replace(
    existing_price: Decimal | None,
    candidate_price: Decimal | None,
    strategy: str,
) -> bool:
    """Decide whether a duplicate candidate should replace the stored row."""
    if strategy == "first":
        return False
    if strategy == "last":
        return True
    if existing_price is None:
        return candidate_price is not None
    if candidate_price is None:
        return False
    if strategy == "lowest_price":
        return candidate_price < existing_price
    if strategy == "highest_price":
        return candidate_price > existing_price
    raise ValueError(f"Unsupported keep_duplicate strategy: {strategy}")


def normalize_rows(
    rows: Iterable[dict[str, Any]],
    config: NormalizationConfig | None = None,
) -> tuple[list[dict[str, Any]], NormalizationReport]:
    """Clean, validate, and deduplicate supplier price list rows."""
    cfg = config or NormalizationConfig()
    report = NormalizationReport()

    dedup_index: dict[str, int] = {}
    output: list[dict[str, Any]] = []

    for raw_row in rows:
        report.total_input_rows += 1

        sku = normalize_sku(_resolve_field(raw_row, cfg.sku_column))
        name = normalize_text(_resolve_field(raw_row, cfg.name_column))

        if not sku and not name:
            report.dropped_empty_rows += 1
            continue

        raw_price = _resolve_field(raw_row, cfg.price_column)
        price = parse_price(raw_price, precision=cfg.price_precision)

        if price is None or price < cfg.min_price:
            if cfg.drop_invalid_prices:
                report.dropped_invalid_price_rows += 1
                continue
            price = None

        currency = cfg.default_currency.upper()
        if cfg.currency_column:
            raw_currency = normalize_text(_resolve_field(raw_row, cfg.currency_column))
            if raw_currency:
                currency = raw_currency.upper()

        normalized = {
            "sku": sku,
            "name": name,
            "price": f"{price:.{cfg.price_precision}f}" if price is not None else "",
            "currency": currency,
        }

        dedup_key = sku if cfg.deduplicate_by == "sku" else name.lower()
        if dedup_key and dedup_key in dedup_index:
            report.duplicates_removed += 1
            existing_pos = dedup_index[dedup_key]
            existing_price = parse_price(
                output[existing_pos]["price"], precision=cfg.price_precision
            )
            if _should_replace(existing_price, price, cfg.keep_duplicate):
                output[existing_pos] = normalized
            continue

        if dedup_key:
            dedup_index[dedup_key] = len(output)
        output.append(normalized)

    report.valid_output_rows = len(output)
    return output, report
