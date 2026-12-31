# price-list-normalizer

[![CI](https://github.com/adamvisaev99-jpg/price-list-normalizer/actions/workflows/ci.yml/badge.svg)](https://github.com/adamvisaev99-jpg/price-list-normalizer/actions/workflows/ci.yml)
[![License: MIT](https://img.shields.io/badge/License-MIT-blue.svg)](LICENSE)
[![Python 3.10+](https://img.shields.io/badge/python-3.10%2B-blue.svg)](pyproject.toml)

A lightweight Python CLI tool and library for cleaning, deduplicating, and normalizing messy supplier CSV and Excel (`.xlsx`) price lists into a consistent format ready for import into e-commerce catalogs, ERP systems, or spreadsheets.

## Why this project exists

Wholesale and retail suppliers routinely send price lists with inconsistent formatting: mixed decimal separators (`$1,250.00` vs `1 190,50`), non-breaking spaces, irregular SKU casing, duplicate entries, and rows with broken prices (`N/A`, `0`, or blank cells). `price-list-normalizer` automates this cleanup pipeline in a single command.

## Features

- **CSV & Excel support:** Read and export both `.csv` (with automatic delimiter detection for `,`, `;`, `\t`, `|`) and `.xlsx` files.
- **Smart price parsing:** Handles currency symbols, thousands separators, European/US decimal formats, and rounds cleanly using `Decimal`.
- **Flexible deduplication:** Deduplicate by `sku` or `name` using configurable strategies (`lowest_price`, `highest_price`, `first`, `last`).
- **Text & SKU cleanup:** Strips stray whitespace, removes non-breaking spaces, and normalizes SKU/currency casing.
- **Validation reporting:** Drops empty or invalid-price rows (optional) and prints a clear processing summary.

## Installation

```bash
git clone [https://github.com/adamvisaev99-jpg/price-list-normalizer.git](https://github.com/adamvisaev99-jpg/price-list-normalizer.git)
cd price-list-normalizer
pip install -e .
```

For development and running tests:

```bash
pip install -e ".[dev]"
pytest -v
```

## Quick Start (CLI)

Run the tool on the included sample file:

```bash
price-normalizer examples/sample_supplier_prices.csv normalized_prices.xlsx
```

Custom column names and deduplication strategy:

```bash
price-normalizer raw_catalog.xlsx clean_catalog.csv \
  --sku-col "Article" \
  --name-col "Product Title" \
  --price-col "Wholesale Price" \
  --default-currency EUR \
  --keep lowest_price
```

### Example Input (`examples/sample_supplier_prices.csv`)

```csv
SKU,Name,Price,Currency
 ab-101 ,  Oak Dining Table 160cm ,"$1,250.00",USD
ab-101,Oak Dining Table 160cm,"1 190,50",usd
cd-205,Velvet   Armchair   Gray,340.5,USD
ef-310,Modern Floor Lamp,N/A,USD
,,,
gh-402,  Solid Wood   Bookshelf ,€499.90,eur
```

### Output

| sku | name | price | currency |
| :--- | :--- | :--- | :--- |
| AB-101 | Oak Dining Table 160cm | 1190.50 | USD |
| CD-205 | Velvet Armchair Gray | 340.50 | USD |
| GH-402 | Solid Wood Bookshelf | 499.90 | EUR |

## Python API

```python
from price_normalizer import NormalizationConfig, normalize_rows
from price_normalizer.io_utils import read_rows, write_rows

raw_rows = read_rows("examples/sample_supplier_prices.csv")
config = NormalizationConfig(keep_duplicate="lowest_price", default_currency="USD")

clean_rows, report = normalize_rows(raw_rows, config=config)
write_rows(clean_rows, "clean_prices.csv")
print(report)
```

## Roadmap

- [ ] YAML/JSON supplier mapping profiles for recurring imports
- [ ] Optional currency conversion using configurable exchange rates
- [ ] Fuzzy product name matching for suppliers without SKU codes
- [ ] Batch processing for entire directories of price lists
- [ ] PyPI package release and extended edge-case test coverage

## License

This project is licensed under the MIT License — see the [LICENSE](LICENSE) file for details.
