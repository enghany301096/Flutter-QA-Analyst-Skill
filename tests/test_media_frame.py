#!/usr/bin/env python3
import importlib.util
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'scripts'))

from media import RECORDING_DURATION_SLACK, offset, offset_outside_recording  # noqa: E402
from recording_bounds import RECORDING_DURATION_SLACK as BOUNDS_SLACK  # noqa: E402

BUILD_REPORT = ROOT / 'scripts' / 'build_report.py'
_spec = importlib.util.spec_from_file_location('build_report', BUILD_REPORT)
build_report = importlib.util.module_from_spec(_spec)
assert _spec.loader is not None
_spec.loader.exec_module(build_report)


class FrameOffsetBoundsTest(unittest.TestCase):
    duration = 120.0

    def test_exact_end_timestamp_allowed(self):
        sec = offset('00:02:00')
        self.assertEqual(sec, self.duration)
        self.assertFalse(offset_outside_recording(sec, self.duration))

    def test_duration_plus_slack_allowed(self):
        sec = self.duration + RECORDING_DURATION_SLACK
        self.assertFalse(offset_outside_recording(sec, self.duration))
        self.assertEqual(build_report.RECORDING_DURATION_SLACK, BOUNDS_SLACK)

    def test_slack_matches_report_validate(self):
        slack = RECORDING_DURATION_SLACK
        end = build_report.seconds('00:02:00')
        self.assertTrue(0 <= end <= self.duration + slack)
        self.assertFalse(offset_outside_recording(end, self.duration))
        beyond = self.duration + slack + 0.001
        self.assertTrue(beyond > self.duration + slack)
        self.assertTrue(offset_outside_recording(beyond, self.duration))

    def test_beyond_slack_rejected(self):
        sec = offset('00:02:00.002')
        self.assertGreater(sec, self.duration + RECORDING_DURATION_SLACK)
        self.assertTrue(offset_outside_recording(sec, self.duration))


if __name__ == '__main__':
    unittest.main()