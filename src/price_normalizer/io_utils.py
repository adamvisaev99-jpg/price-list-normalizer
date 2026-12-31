"""CSV and Excel (XLSX) I/O helpers for supplier price lists."""

from __future__ import annotations

import csv
from pathlib import Path
from typing import Any

from openpyxl import Workbook, load_workbook


DEFAULT_FIELDNAMES = ["sku", "name", "price", "currency"]


def _detect_csv_delimiter(sample: str) -> str:
    """Detect common CSV delimiters, falling back to comma."""
    try:
        dialect = csv.Sniffer().sniff(sample, delimiters=",;\t|")
        return dialect.delimiter
    except csv.Error:
        return ";" if sample.count(";") > sample.count(",") else ","


def read_rows(path: str | Path, sheet_name: str | None = None) -> list[dict[str, Any]]:
    """Read rows from a CSV or XLSX file into a list of dictionaries."""
    file_path = Path(path)
    if not file_path.exists():
        raise FileNotFoundError(f"Input file not found: {file_path}")

    suffix = file_path.suffix.lower()
    if suffix == ".csv":
        return _read_csv(file_path)
    if suffix in {".xlsx", ".xlsm"}:
        return _read_xlsx(file_path, sheet_name=sheet_name)

    raise ValueError(f"Unsupported input format: '{suffix}'. Use .csv or .xlsx.")


def _read_csv(file_path: Path) -> list[dict[str, Any]]:
    with file_path.open("r", encoding="utf-8-sig", newline="") as fh:
        sample = fh.read(4096)
        fh.seek(0)
        delimiter = _detect_csv_delimiter(sample)
        reader = csv.DictReader(fh, delimiter=delimiter)
        return [dict(row) for row in reader]


def _read_xlsx(file_path: Path, sheet_name: str | None = None) -> list[dict[str, Any]]:
    workbook = load_workbook(file_path, read_only=True, data_only=True)
    try:
        sheet = workbook[sheet_name] if sheet_name else workbook.active
        rows_iter = sheet.iter_rows(values_only=True)
        raw_headers = next(rows_iter, None)
        if raw_headers is None:
            return []

        headers = [
            str(cell).strip() if cell is not None else f"column_{idx}"
            for idx, cell in enumerate(raw_headers)
        ]

        result: list[dict[str, Any]] = []
        for values in rows_iter:
            row_dict = {
                headers[idx]: values[idx] if idx < len(values) else None
                for idx in range(len(headers))
            }
            result.append(row_dict)
        return result
    finally:
        workbook.close()


def write_rows(rows: list[dict[str, Any]], path: str | Path) -> None:
    """Write normalized rows to a CSV or XLSX file."""
    file_path = Path(path)
    file_path.parent.mkdir(parents=True, exist_ok=True)

    fieldnames = list(rows[0].keys()) if rows else DEFAULT_FIELDNAMES
    suffix = file_path.suffix.lower()

    if suffix == ".csv":
        with file_path.open("w", encoding="utf-8-sig", newline="") as fh:
            writer = csv.DictWriter(fh, fieldnames=fieldnames)
            writer.writeheader()
            writer.writerows(rows)
        return

    if suffix == ".xlsx":
        workbook = Workbook()
        sheet = workbook.active
        sheet.title = "Normalized"
        sheet.append(fieldnames)
        for row in rows:
            sheet.append([row.get(col, "") for col in fieldnames])
        workbook.save(file_path)
        return

    raise ValueError(f"Unsupported output format: '{suffix}'. Use .csv or .xlsx.")
