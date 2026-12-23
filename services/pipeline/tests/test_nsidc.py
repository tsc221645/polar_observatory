import io
import unittest

from polar_pipeline.nsidc import parse_nsidc_csv


FIXTURE = """Year,Month,Day,Extent,Missing
,,,Million square kilometers,
1978,10,26,10.123,0
1978,10,28,10.456,0
1978,10,30,,1
1978,13,31,10.1,0
1978,11,1,-1,0
"""


class NsidcParserTests(unittest.TestCase):
    def test_parse_normalizes_units_and_preserves_missing_values(self) -> None:
        accepted, rejected = parse_nsidc_csv(io.StringIO(FIXTURE))

        self.assertEqual(len(accepted), 3)
        self.assertEqual(accepted[0].value, 10_123_000)
        self.assertEqual(accepted[0].original_value, 10.123)
        self.assertIsNone(accepted[2].value)
        self.assertEqual(accepted[2].quality_flag, "missing_value")
        self.assertEqual([item.reason_code for item in rejected], ["invalid_date", "negative_extent"])


    def test_parser_keeps_row_locations_for_quarantine(self) -> None:
        _, rejected = parse_nsidc_csv(io.StringIO(FIXTURE))

        self.assertEqual([item.row_number for item in rejected], [6, 7])
