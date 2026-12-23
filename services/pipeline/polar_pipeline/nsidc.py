from __future__ import annotations

import csv
from dataclasses import dataclass
from datetime import date
from pathlib import Path
from typing import TextIO


MILLION_KM2 = "million square kilometers"


@dataclass(frozen=True)
class Observation:
    entity_key: str
    metric: str
    observed_at: date
    value: float | None
    unit: str
    original_value: float | None
    original_unit: str
    quality_flag: str
    row_number: int


@dataclass(frozen=True)
class RejectedRow:
    row_number: int
    reason_code: str
    values: dict[str, str]


def parse_nsidc_csv(stream: TextIO) -> tuple[list[Observation], list[RejectedRow]]:
    """Parse the NSIDC southern daily extent CSV without mutating source data.

    NSIDC files include a units/metadata row after the header. Non-data rows are
    skipped only when they are recognizable metadata; malformed data rows are
    returned as quarantine candidates instead of being silently discarded.
    """
    reader = csv.DictReader(stream)
    required = {"Year", "Month", "Day", "Extent", "Missing"}
    if not reader.fieldnames or not required.issubset(reader.fieldnames):
        raise ValueError("NSIDC CSV is missing one or more required columns")

    accepted: list[Observation] = []
    rejected: list[RejectedRow] = []
    for row_number, raw in enumerate(reader, start=2):
        row = {key: (value or "").strip() for key, value in raw.items() if key is not None}
        if _is_units_row(row):
            continue
        try:
            accepted.append(_parse_data_row(row, row_number))
        except ValueError as error:
            rejected.append(RejectedRow(row_number, str(error), row))
    return accepted, rejected


def parse_nsidc_file(path: Path) -> tuple[list[Observation], list[RejectedRow]]:
    with path.open("r", encoding="utf-8", newline="") as stream:
        return parse_nsidc_csv(stream)


def _is_units_row(row: dict[str, str]) -> bool:
    content = " ".join(row.values()).lower()
    return "million square kilometer" in content and not row.get("Year", "").isdigit()


def _parse_data_row(row: dict[str, str], row_number: int) -> Observation:
    try:
        observed_at = date(int(row["Year"]), int(row["Month"]), int(row["Day"]))
    except (KeyError, TypeError, ValueError) as error:
        raise ValueError("invalid_date") from error

    missing = row.get("Missing", "").lower()
    raw_extent = row.get("Extent", "")
    if missing in {"1", "true", "yes"} or raw_extent.lower() in {"", "na", "n/a", "null", "-"}:
        value = None
        original_value = None
        quality = "missing_value"
    else:
        try:
            original_value = float(raw_extent)
        except ValueError as error:
            raise ValueError("invalid_extent") from error
        if original_value < 0:
            raise ValueError("negative_extent")
        value = original_value * 1_000_000
        quality = "accepted"

    return Observation(
        entity_key="hemisphere:south",
        metric="sea_ice_extent",
        observed_at=observed_at,
        value=value,
        unit="km2",
        original_value=original_value,
        original_unit="million_km2",
        quality_flag=quality,
        row_number=row_number,
    )
