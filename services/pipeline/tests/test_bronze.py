import hashlib
import json
import tempfile
import unittest
from pathlib import Path

from polar_pipeline.bronze import stage_bronze


class BronzeTests(unittest.TestCase):
    def test_stage_bronze_is_idempotent_and_records_checksum(self) -> None:
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            source = root / "sample.csv"
            source.write_text("synthetic fixture\n", encoding="utf-8")
            output = root / "bronze"

            first_manifest = stage_bronze(source, output, source_slug="nsidc", source_version="4", synthetic=True)
            first_manifest_bytes = first_manifest.read_bytes()
            second_manifest = stage_bronze(source, output, source_slug="nsidc", source_version="4", synthetic=True)

            self.assertEqual(first_manifest, second_manifest)
            self.assertEqual(second_manifest.read_bytes(), first_manifest_bytes)
            payload = json.loads(first_manifest.read_text(encoding="utf-8"))
            expected = hashlib.sha256(source.read_bytes()).hexdigest()
            self.assertEqual(payload["artifact"]["sha256"], expected)
            self.assertEqual(payload["artifact"]["bytes"], source.stat().st_size)
            self.assertTrue(payload["synthetic"])
