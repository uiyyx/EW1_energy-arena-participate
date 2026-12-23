"""Offline unit tests for missed-deadline auto-skip logic in 01_script_clock_and_main.py."""

import contextlib
from datetime import datetime, timedelta, timezone
import importlib.util
import io
from pathlib import Path
import unittest


MODULE_PATH = Path(__file__).resolve().parent.parent / "01_script_clock_and_main.py"
SPEC = importlib.util.spec_from_file_location("clock_and_main_mod", MODULE_PATH)
assert SPEC is not None and SPEC.loader is not None
mod = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(mod)


TZ_CET = timezone(timedelta(hours=1))


def make_target_entry(name: str, compute_times: dict[int, datetime], submitted: dict[int, bool] | None = None) -> dict:
    submitted = submitted or {}
    entry = {name: datetime(2026, 12, 24, 0, 0, tzinfo=TZ_CET)}
    for s in range(1, 9):
        entry[f"compute_S{s}_at"] = compute_times[s]
        entry[f"submitted_S{s}"] = submitted.get(s, False)
    return entry


class DeadlineSkipLogicTests(unittest.TestCase):
    def setUp(self):
        self.now = datetime(2026, 12, 23, 12, 0, 0, tzinfo=TZ_CET)

    def _call(self, targets: dict):
        buf = io.StringIO()
        with contextlib.redirect_stdout(buf):
            result = mod.is_it_time_to_compute_the_next_payload(self.now, targets)
        return result, buf.getvalue()

    def test_past_deadline_unsubmitted_is_marked_true_and_not_computed(self):
        times = {s: self.now - timedelta(minutes=30, seconds=1) for s in range(1, 9)}
        targets = {"Target_X__2026-12-24": make_target_entry("Target_X__2026-12-24", times)}

        result, output = self._call(targets)

        self.assertEqual(result, {})
        for s in range(1, 9):
            self.assertTrue(targets["Target_X__2026-12-24"][f"submitted_S{s}"])
            self.assertIn(f"[SKIP] Deadline für Target_X__2026-12-24 S{s} überschritten", output)

    def test_already_submitted_past_deadline_emits_no_skip_log(self):
        times = {s: self.now - timedelta(hours=2) for s in range(1, 9)}
        submitted = {s: True for s in range(1, 9)}
        targets = {"Target_X__2026-12-24": make_target_entry("Target_X__2026-12-24", times, submitted)}

        result, output = self._call(targets)

        self.assertEqual(result, {})
        self.assertNotIn("[SKIP]", output)
        for s in range(1, 9):
            self.assertTrue(targets["Target_X__2026-12-24"][f"submitted_S{s}"])

    def test_exactly_at_deadline_is_still_queued_and_remains_false(self):
        times = {s: self.now - timedelta(minutes=30) for s in range(1, 9)}
        targets = {"Target_X__2026-12-24": make_target_entry("Target_X__2026-12-24", times)}

        result, output = self._call(targets)

        self.assertEqual(len(result), 8)
        self.assertNotIn("[SKIP]", output)
        for s in range(1, 9):
            key = f"Target_X__2026-12-24 S{s}"
            self.assertIn(key, result)
            self.assertFalse(targets["Target_X__2026-12-24"][f"submitted_S{s}"])

    def test_inside_window_and_exact_compute_time_are_queued(self):
        times = {
            1: self.now,
            2: self.now - timedelta(minutes=5),
            3: self.now - timedelta(minutes=15),
            4: self.now - timedelta(minutes=29, seconds=59),
            5: self.now + timedelta(seconds=1),
            6: self.now + timedelta(minutes=10),
            7: self.now + timedelta(hours=1),
            8: self.now + timedelta(days=1),
        }
        targets = {"Target_X__2026-12-24": make_target_entry("Target_X__2026-12-24", times)}

        result, output = self._call(targets)

        self.assertEqual(
            set(result.keys()),
            {f"Target_X__2026-12-24 S{s}" for s in (1, 2, 3, 4)},
        )
        self.assertNotIn("[SKIP]", output)
        for s in range(1, 9):
            self.assertFalse(targets["Target_X__2026-12-24"][f"submitted_S{s}"])

    def test_mixed_slots_and_idempotency_on_second_check(self):
        times = {
            1: self.now - timedelta(minutes=60),  # already submitted -> untouched
            2: self.now - timedelta(minutes=45),  # expired, unsubmitted -> auto-skip
            3: self.now - timedelta(minutes=31),  # expired, unsubmitted -> auto-skip
            4: self.now - timedelta(minutes=30),  # exact deadline -> queue
            5: self.now - timedelta(minutes=10),  # in window -> queue
            6: self.now,                          # exact start -> queue
            7: self.now + timedelta(minutes=5),   # future -> ignore
            8: self.now + timedelta(minutes=60),  # future -> ignore
        }
        submitted = {1: True}
        targets = {"Target_Mix__2026-12-24": make_target_entry("Target_Mix__2026-12-24", times, submitted)}

        result1, output1 = self._call(targets)
        self.assertEqual(
            set(result1.keys()),
            {f"Target_Mix__2026-12-24 S{s}" for s in (4, 5, 6)},
        )
        self.assertEqual(output1.count("[SKIP]"), 2)
        self.assertIn("Target_Mix__2026-12-24 S2", output1)
        self.assertIn("Target_Mix__2026-12-24 S3", output1)
        self.assertTrue(targets["Target_Mix__2026-12-24"]["submitted_S1"])
        self.assertTrue(targets["Target_Mix__2026-12-24"]["submitted_S2"])
        self.assertTrue(targets["Target_Mix__2026-12-24"]["submitted_S3"])
        for s in (4, 5, 6, 7, 8):
            self.assertFalse(targets["Target_Mix__2026-12-24"][f"submitted_S{s}"])

        # Second check at same timestamp: no duplicate [SKIP] logs for S2/S3.
        result2, output2 = self._call(targets)
        self.assertEqual(
            set(result2.keys()),
            {f"Target_Mix__2026-12-24 S{s}" for s in (4, 5, 6)},
        )
        self.assertNotIn("[SKIP]", output2)

        # Later check (+31 min): S4/S5/S6 passed their deadlines and are auto-skipped;
        # S7 (originally +5 min) is now inside its window (26 min elapsed) and gets queued;
        # S8 (originally +60 min) is still in the future.
        self.now = self.now + timedelta(minutes=31)
        result3, output3 = self._call(targets)
        self.assertEqual(set(result3.keys()), {"Target_Mix__2026-12-24 S7"})
        self.assertEqual(output3.count("[SKIP]"), 3)
        for s in (1, 2, 3, 4, 5, 6):
            self.assertTrue(targets["Target_Mix__2026-12-24"][f"submitted_S{s}"])
        self.assertFalse(targets["Target_Mix__2026-12-24"]["submitted_S7"])
        self.assertFalse(targets["Target_Mix__2026-12-24"]["submitted_S8"])


if __name__ == "__main__":
    unittest.main()
