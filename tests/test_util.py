"""Tests for Floppy date parsing and all-day detection."""

from __future__ import annotations

import sys
import unittest
from datetime import UTC, datetime
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "custom_components" / "floppy"))

from util import is_all_day, normalize_url, parse_datetime, quote_path_segment


class UtilTests(unittest.TestCase):
    def test_parse_offset_datetime(self):
        parsed = parse_datetime("2026-12-02T20:00:00-05:00")
        self.assertEqual(parsed, datetime(2026, 12, 3, 1, 0, tzinfo=UTC))

    def test_parse_z_datetime(self):
        parsed = parse_datetime("2026-12-02T20:00:00Z")
        self.assertIsNotNone(parsed)
        self.assertEqual(parsed.utcoffset().total_seconds(), 0)

    def test_parse_invalid(self):
        self.assertIsNone(parse_datetime(None))
        self.assertIsNone(parse_datetime("not-a-date"))

    def test_date_only_times(self):
        for value in (
            "2026-12-02T00:00:00-05:00",
            "2026-12-02T07:59:59.999999-05:00",
            "2026-12-02T11:59:59.999999-05:00",
            "2026-12-02T23:59:59.999999-05:00",
            "2026-11-30T11:59:59.999999Z",
        ):
            self.assertTrue(is_all_day(parse_datetime(value)), value)

    def test_real_air_time(self):
        self.assertFalse(is_all_day(parse_datetime("2026-12-02T20:00:00-05:00")))

    def test_normalize_url(self):
        self.assertEqual(normalize_url("HTTP://Floppy.TEST:8000/"), "http://floppy.test:8000")

    def test_quote_path_segment(self):
        self.assertEqual(quote_path_segment("show-1_2"), "show-1_2")
        with self.assertRaises(ValueError):
            quote_path_segment("../show")


if __name__ == "__main__":
    unittest.main()


def test_naive_datetime_gets_local_timezone():
    parsed = parse_datetime("2026-12-02T20:00:00")
    assert parsed is not None
    assert parsed.tzinfo is not None
