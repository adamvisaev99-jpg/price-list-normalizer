"""Unit tests for price list normalization and I/O."""

from decimal import Decimal
from pathlib import Path

import pytest

from price_normalizer.cleaner import (
    NormalizationConfig,
    normalize_rows,
    normalize_sku,
    normalize_text,
    parse_price,
)
from price_normalizer.cli import main
from price_normalizer.io_utils import read_rows, write_rows


@pytest.mark.parametrize(
    ("raw", "expected"),
    [
        ("$1,250.00", Decimal("1250.00")),
        ("1 190,50", Decimal("1190.50")),
        ("€499.90", Decimal("499.90")),
        ("1.250,75 RUB", Decimal("1250.75")),
        ("1,250", Decimal("1250.00")),
        (340.5, Decimal("340.50")),
        ("N/A", None),
        ("", None),
        (None, None),
        (True, None),
    ],
)
def test_parse_price(raw, expected):
    assert parse_price(raw) == expected


def test_normalize_text_and_sku():
    assert normalize_text("  Oak   Dining\u00a0Table  ") == "Oak Dining Table"
    assert normalize_sku("  ab-101 ") == "AB-101"


def test_normalize_rows_deduplication_and_filtering():
    raw_rows = [
        {"SKU": " ab-101 ", "Name": " Oak  Table ", "Price": "$1,250.00", "Currency": "usd"},
        {"SKU": "ab-101", "Name": "Oak Table", "Price": "1 190,50", "Currency": "USD"},
        {"SKU": "ef-310", "Name": "Broken Item", "Price": "N/A", "Currency": "USD"},
        {"SKU": "", "Name": "   ", "Price": "", "Currency": ""},
        {"SKU": "cd-205", "Name": "Chair", "Price": "0", "Currency": "USD"},
    ]

    rows, report = normalize_rows(raw_rows)

    assert len(rows) == 1
    assert rows[0] == {
        "sku": "AB-101",
        "name": "Oak Table",
        "price": "1190.50",
        "currency": "USD",
    }
    assert report.total_input_rows == 5
    assert report.valid_output_rows == 1
    assert report.dropped_empty_rows == 1
    assert report.dropped_invalid_price_rows == 2
    assert report.duplicates_removed == 1


def test_normalize_rows_keep_highest_price():
    raw_rows = [
        {"sku": "X-1", "name": "Lamp", "price": "100"},
        {"sku": "x-1", "name": "Lamp", "price": "150"},
    ]
    config = NormalizationConfig(keep_duplicate="highest_price", default_currency="EUR")
    rows, report = normalize_rows(raw_rows, config=config)

    assert rows[0]["price"] == "150.00"
    assert rows[0]["currency"] == "EUR"
    assert report.duplicates_removed == 1


def test_csv_and_xlsx_roundtrip_via_cli(tmp_path: Path):
    input_csv = tmp_path / "input.csv"
    output_xlsx = tmp_path / "output.xlsx"

    input_csv.write_text(
        "SKU;Name;Price;Currency\n"
        "ab-101;Oak Table;1 200,00;USD\n"
        "ab-101;Oak Table;1 150,50;USD\n",
        encoding="utf-8",
    )

    exit_code = main([str(input_csv), str(output_xlsx)])
    assert exit_code == 0
    assert output_xlsx.exists()

    loaded = read_rows(output_xlsx)
    assert len(loaded) == 1
    assert loaded[0]["sku"] == "AB-101"
    assert str(loaded[0]["price"]) == "1150.50"

    re_exported = tmp_path / "clean.csv"
    write_rows(loaded, re_exported)
    assert re_exported.exists()
