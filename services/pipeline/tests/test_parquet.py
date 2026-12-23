import importlib.util
import tempfile
import unittest
from datetime import date
from pathlib import Path

from polar_pipeline.silver import SilverBatch, SilverObservation, write_parquet


@unittest.skipUnless(importlib.util.find_spec("pyarrow"), "PyArrow is not installed")
class ParquetTests(unittest.TestCase):
    def test_writes_typed_parquet_with_nullable_value(self) -> None:
        import pyarrow.parquet as parquet

        batch = SilverBatch(
            observations=[
                SilverObservation(
                    source_slug="nsidc",
                    source_version="4",
                    artifact_sha256="c" * 64,
                    entity_key="hemisphere:south",
                    metric="sea_ice_extent",
                    observed_at=date(2024, 1, 1),
                    value=None,
                    unit="km2",
                    original_value=None,
                    original_unit="million_km2",
                    quality_flag="missing_value",
                    source_row=3,
                )
            ],
            quarantine=[],
        )
        with tempfile.TemporaryDirectory() as directory:
            path = write_parquet(batch, Path(directory) / "observations.parquet")
            table = parquet.read_table(path)
            self.assertEqual(str(table.schema.field("observed_at").type), "date32[day]")
            self.assertEqual(str(table.schema.field("value").type), "double")
            self.assertEqual(table.num_rows, 1)
            self.assertIsNone(table.column("value")[0].as_py())
