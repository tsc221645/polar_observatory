import json
import tempfile
import unittest
from datetime import date
from pathlib import Path

from polar_pipeline.nsidc import Observation, RejectedRow
from polar_pipeline.silver import build_silver, write_silver


def observation(row: int, value: float) -> Observation:
    return Observation(
        entity_key="hemisphere:south",
        metric="sea_ice_extent",
        observed_at=date(2024, 1, 1),
        value=value,
        unit="km2",
        original_value=value / 1_000_000,
        original_unit="million_km2",
        quality_flag="accepted",
        row_number=row,
    )


class SilverTests(unittest.TestCase):
    def test_deduplicates_exact_rows_and_quarantines_conflicts(self) -> None:
        batch = build_silver(
            [observation(3, 10_000_000), observation(4, 10_000_000), observation(5, 11_000_000)],
            [RejectedRow(6, "invalid_date", {"Year": "bad"})],
            source_slug="nsidc",
            source_version="4",
            artifact_sha256="a" * 64,
        )

        self.assertEqual(len(batch.observations), 1)
        self.assertEqual([item.reason_code for item in batch.quarantine], ["invalid_date", "duplicate_exact", "duplicate_conflict"])
        self.assertEqual(batch.observations[0].artifact_sha256, "a" * 64)

    def test_writes_jsonl_and_reconciled_manifest(self) -> None:
        batch = build_silver(
            [observation(3, 10_000_000)],
            [],
            source_slug="nsidc",
            source_version="4",
            artifact_sha256="b" * 64,
        )
        with tempfile.TemporaryDirectory() as directory:
            paths = write_silver(batch, Path(directory))
            manifest = json.loads(paths["manifest"].read_text(encoding="utf-8"))
            self.assertEqual(manifest["accepted_count"], 1)
            self.assertEqual(manifest["quarantined_count"], 0)
            record = json.loads(paths["observations"].read_text(encoding="utf-8"))
            self.assertEqual(record["observed_at"], "2024-01-01")
            self.assertEqual(record["artifact_sha256"], "b" * 64)
