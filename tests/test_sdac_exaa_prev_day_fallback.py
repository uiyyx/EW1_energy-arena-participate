"""Offline unit tests for previous-day fallback in SDAC and EXAA retrieval."""

from datetime import timedelta
import importlib.util
import os
from pathlib import Path
import unittest
from unittest.mock import Mock, patch

import pandas as pd


MODULE_PATH = Path(__file__).resolve().parent.parent / "02_compute_payload.py"
SPEC = importlib.util.spec_from_file_location("compute_payload_mod", MODULE_PATH)
assert SPEC is not None and SPEC.loader is not None
mod = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(mod)


NS = "urn:iec62325.351:tc57wg16:451-3:publicationdocument:7:3"


def build_entsoe_xml(periods: list[dict]) -> bytes:
    """Builds a minimal ENTSO-E A44 XML payload.

    Each item in `periods` has keys:
      - seq: "1" (SDAC) or "2" (EXAA)
      - start: pd.Timestamp (tz-aware)
      - end: pd.Timestamp (tz-aware)
      - points: list of (position_1_based, price)
      - curve_type: optional string, e.g. "A01" or "A03"
      - resolution: optional string, defaults to "PT15M"
    """
    ts_blocks: list[str] = []
    for p in periods:
        seq = p["seq"]
        start_str = p["start"].tz_convert("UTC").strftime("%Y-%m-%dT%H:%MZ")
        end_str = p["end"].tz_convert("UTC").strftime("%Y-%m-%dT%H:%MZ")
        resolution = p.get("resolution", "PT15M")
        curve_type = p.get("curve_type")
        curve_xml = f"<curveType>{curve_type}</curveType>" if curve_type else ""
        pts_xml = "".join(
            f"<Point><position>{pos}</position><price.amount>{val}</price.amount></Point>"
            for pos, val in p["points"]
        )
        ts_blocks.append(
            "<TimeSeries>"
            f"<classificationSequence_AttributeInstanceComponent.position>{seq}"
            "</classificationSequence_AttributeInstanceComponent.position>"
            f"{curve_xml}"
            "<Period>"
            f"<timeInterval><start>{start_str}</start><end>{end_str}</end></timeInterval>"
            f"<resolution>{resolution}</resolution>"
            f"{pts_xml}"
            "</Period>"
            "</TimeSeries>"
        )
    xml = (
        f'<?xml version="1.0" encoding="UTF-8"?>'
        f'<Publication_MarketDocument xmlns="{NS}">'
        f'{"".join(ts_blocks)}'
        f"</Publication_MarketDocument>"
    )
    return xml.encode("utf-8")


def make_points(count: int, base: float) -> list[tuple[int, float]]:
    return [(i + 1, round(base + i * 0.5, 4)) for i in range(count)]


def expected_dict(base: float) -> dict[int, float]:
    return {step: float(round(base + (step - 1) * 0.5, 4)) for step in range(1, 97)}


FUNCTIONS = [
    ("SDAC D-7", mod.get__price_sdac_d_7__eur_pro_mwh, "1", 7),
    ("SDAC D-2", mod.get__price_sdac_d_2__eur_pro_mwh, "1", 2),
    ("SDAC D-1", mod.get__price_sdac_d_1__eur_pro_mwh, "1", 1),
    ("EXAA W26toNOW", mod.get__price_exaa_d_W26toNOW__eur_pro_mwh, "2", 0),
]


def target_window(target_start_str: str, offset_days: int) -> tuple[pd.Timestamp, pd.Timestamp]:
    ts = pd.Timestamp(target_start_str)
    if ts.tzinfo is None:
        ts = ts.tz_localize("Europe/Berlin")
    if offset_days == 0:
        day_berlin = ts.tz_convert("Europe/Berlin").normalize()
        return day_berlin.tz_convert("UTC"), (day_berlin + timedelta(days=1)).tz_convert("UTC")
    start_utc = (ts - timedelta(days=offset_days)).tz_convert("UTC")
    return start_utc, start_utc + timedelta(days=1)


class SdacExaaPrevDayFallbackTests(unittest.TestCase):
    TARGET_START = "2026-12-23T00:00:00+01:00"

    def setUp(self):
        # These tests cover the ENTSO-E previous-day path. Disable the newer
        # market fallbacks so no live HTTP request is made.
        self._ec_patcher = patch.object(
            mod,
            "_get_energy_charts_fallback_96",
            side_effect=RuntimeError("Energy-Charts disabled in test"),
        )
        self._ec_patcher.start()
        self.addCleanup(self._ec_patcher.stop)
        self._exaa_patcher = patch.object(
            mod,
            "_get_exaa_fallback_96",
            side_effect=RuntimeError("EXAA-Website disabled in test"),
        )
        self._exaa_patcher.start()
        self.addCleanup(self._exaa_patcher.stop)

    def _run_with_mock_xml(self, fn, responses):
        mock_client = Mock()
        if isinstance(responses, list):
            mock_client.query_day_ahead_prices.side_effect = responses
        else:
            mock_client.query_day_ahead_prices.return_value = responses
        with (
            patch.object(mod, "load_dotenv"),
            patch.dict(os.environ, {"ENTSOE_API_KEY": "test-key"}),
            patch.object(mod, "EntsoeRawClient", return_value=mock_client),
        ):
            result = fn(self.TARGET_START)
        return result, mock_client

    def test_complete_target_day_uses_target_without_fallback(self):
        for label, fn, seq, offset in FUNCTIONS:
            with self.subTest(label=label):
                t_start, t_end = target_window(self.TARGET_START, offset)
                p_start = t_start - timedelta(days=1)
                xml = build_entsoe_xml(
                    [
                        {"seq": seq, "start": p_start, "end": t_start, "points": make_points(96, 10.0)},
                        {"seq": seq, "start": t_start, "end": t_end, "points": make_points(96, 100.0)},
                    ]
                )
                result, client = self._run_with_mock_xml(fn, xml)
                self.assertEqual(result, expected_dict(100.0))
                self.assertEqual(client.query_day_ahead_prices.call_count, 1)

    def test_missing_target_day_falls_back_to_prev_day_in_same_response(self):
        for label, fn, seq, offset in FUNCTIONS:
            with self.subTest(label=label):
                t_start, _ = target_window(self.TARGET_START, offset)
                p_start = t_start - timedelta(days=1)
                xml = build_entsoe_xml(
                    [
                        {"seq": seq, "start": p_start, "end": t_start, "points": make_points(96, 20.0)},
                    ]
                )
                result, client = self._run_with_mock_xml(fn, xml)
                self.assertEqual(result, expected_dict(20.0))
                self.assertEqual(client.query_day_ahead_prices.call_count, 1)

    def test_partial_95_timestamps_falls_back_to_prev_day(self):
        for label, fn, seq, offset in FUNCTIONS:
            with self.subTest(label=label):
                t_start, t_end = target_window(self.TARGET_START, offset)
                p_start = t_start - timedelta(days=1)
                xml = build_entsoe_xml(
                    [
                        {"seq": seq, "start": p_start, "end": t_start, "points": make_points(96, 30.0)},
                        {"seq": seq, "start": t_start, "end": t_end, "points": make_points(95, 200.0)},
                    ]
                )
                result, client = self._run_with_mock_xml(fn, xml)
                self.assertEqual(result, expected_dict(30.0))
                self.assertEqual(client.query_day_ahead_prices.call_count, 1)

    def test_retries_api_for_prev_day_when_not_in_first_response(self):
        for label, fn, seq, offset in FUNCTIONS:
            with self.subTest(label=label):
                t_start, t_end = target_window(self.TARGET_START, offset)
                p_start = t_start - timedelta(days=1)
                xml_target_incomplete = build_entsoe_xml(
                    [
                        {"seq": seq, "start": t_start, "end": t_end, "points": make_points(95, 200.0)},
                    ]
                )
                xml_prev_complete = build_entsoe_xml(
                    [
                        {"seq": seq, "start": p_start, "end": t_start, "points": make_points(96, 40.0)},
                    ]
                )
                result, client = self._run_with_mock_xml(
                    fn, [xml_target_incomplete, xml_prev_complete]
                )
                self.assertEqual(result, expected_dict(40.0))
                self.assertEqual(client.query_day_ahead_prices.call_count, 2)

    def test_empty_first_xml_retries_and_uses_prev_day(self):
        for label, fn, seq, offset in FUNCTIONS:
            with self.subTest(label=label):
                t_start, _ = target_window(self.TARGET_START, offset)
                p_start = t_start - timedelta(days=1)
                xml_empty = build_entsoe_xml([])
                xml_prev_complete = build_entsoe_xml(
                    [
                        {"seq": seq, "start": p_start, "end": t_start, "points": make_points(96, 55.0)},
                    ]
                )
                result, client = self._run_with_mock_xml(fn, [xml_empty, xml_prev_complete])
                self.assertEqual(result, expected_dict(55.0))
                self.assertEqual(client.query_day_ahead_prices.call_count, 2)

    def test_sequence_isolation_on_fallback(self):
        for label, fn, seq, offset in FUNCTIONS:
            other_seq = "2" if seq == "1" else "1"
            with self.subTest(label=label):
                t_start, t_end = target_window(self.TARGET_START, offset)
                p_start = t_start - timedelta(days=1)
                xml = build_entsoe_xml(
                    [
                        # Other market has complete target day; must NOT be used.
                        {"seq": other_seq, "start": t_start, "end": t_end, "points": make_points(96, 999.0)},
                        # Requested market only has previous day; MUST be used.
                        {"seq": seq, "start": p_start, "end": t_start, "points": make_points(96, 65.0)},
                    ]
                )
                result, client = self._run_with_mock_xml(fn, xml)
                self.assertEqual(result, expected_dict(65.0))
                self.assertEqual(client.query_day_ahead_prices.call_count, 1)

    def test_curve_type_a03_complete_day_uses_target(self):
        for label, fn, seq, offset in FUNCTIONS:
            with self.subTest(label=label):
                t_start, t_end = target_window(self.TARGET_START, offset)
                p_start = t_start - timedelta(days=1)
                # Omit position 2 and 3 because they share position 1's price.
                pts = [(1, 100.0)] + [(i + 1, round(100.0 + i * 0.5, 4)) for i in range(3, 96)]
                xml = build_entsoe_xml(
                    [
                        {"seq": seq, "start": p_start, "end": t_start, "points": make_points(96, 15.0)},
                        {"seq": seq, "start": t_start, "end": t_end, "curve_type": "A03", "points": pts},
                    ]
                )
                result, client = self._run_with_mock_xml(fn, xml)
                self.assertEqual(len(result), 96)
                self.assertEqual(result[1], 100.0)
                self.assertEqual(result[2], 100.0)
                self.assertEqual(result[3], 100.0)
                self.assertEqual(result[4], 101.5)
                self.assertEqual(result[96], 147.5)
                self.assertEqual(client.query_day_ahead_prices.call_count, 1)

    def test_curve_type_a03_truncated_period_falls_back_to_prev_day(self):
        for label, fn, seq, offset in FUNCTIONS:
            with self.subTest(label=label):
                t_start, _ = target_window(self.TARGET_START, offset)
                p_start = t_start - timedelta(days=1)
                half_end = t_start + timedelta(hours=12)
                xml = build_entsoe_xml(
                    [
                        {"seq": seq, "start": p_start, "end": t_start, "points": make_points(96, 75.0)},
                        {
                            "seq": seq,
                            "start": t_start,
                            "end": half_end,
                            "curve_type": "A03",
                            "points": make_points(48, 300.0),
                        },
                    ]
                )
                result, client = self._run_with_mock_xml(fn, xml)
                self.assertEqual(result, expected_dict(75.0))
                self.assertEqual(client.query_day_ahead_prices.call_count, 1)

    def test_both_days_missing_raises_runtime_error(self):
        for label, fn, seq, offset in FUNCTIONS:
            with self.subTest(label=label):
                t_start, t_end = target_window(self.TARGET_START, offset)
                xml = build_entsoe_xml(
                    [
                        {"seq": seq, "start": t_start, "end": t_end, "points": make_points(50, 200.0)},
                    ]
                )
                with self.assertRaises(RuntimeError) as ctx:
                    self._run_with_mock_xml(fn, xml)
                self.assertIn("Unvollständige 96er-Serie", str(ctx.exception))

    def test_fallback_series_used_when_target_and_prev_day_missing(self):
        t_start, t_end = target_window(self.TARGET_START, 1)
        idx = pd.date_range(t_start, t_end, freq="15min", tz="UTC", inclusive="left")
        fb = pd.Series([float(500 + i) for i in range(96)], index=idx)
        xml_empty = build_entsoe_xml([])
        mock_client = Mock()
        mock_client.query_day_ahead_prices.return_value = xml_empty
        with (
            patch.object(mod, "load_dotenv"),
            patch.dict(os.environ, {"ENTSOE_API_KEY": "test-key"}),
            patch.object(mod, "EntsoeRawClient", return_value=mock_client),
        ):
            result = mod.get__price_sdac_d_1__eur_pro_mwh(self.TARGET_START, fallback_series=fb)
        self.assertEqual(result, {i + 1: float(500 + i) for i in range(96)})

    def test_exaa_spring_dst_92_slots_falls_back_to_prev_96_day(self):
        dst_target = "2026-03-29T00:00:00+01:00"
        t_start = pd.Timestamp("2026-03-29 00:00", tz="Europe/Berlin").tz_convert("UTC")
        t_end = pd.Timestamp("2026-03-30 00:00", tz="Europe/Berlin").tz_convert("UTC")
        p_start = pd.Timestamp("2026-03-28 00:00", tz="Europe/Berlin").tz_convert("UTC")
        xml = build_entsoe_xml(
            [
                {"seq": "2", "start": p_start, "end": t_start, "points": make_points(96, 80.0)},
                {"seq": "2", "start": t_start, "end": t_end, "points": make_points(92, 400.0)},
            ]
        )
        mock_client = Mock()
        mock_client.query_day_ahead_prices.return_value = xml
        with (
            patch.object(mod, "load_dotenv"),
            patch.dict(os.environ, {"ENTSOE_API_KEY": "test-key"}),
            patch.object(mod, "EntsoeRawClient", return_value=mock_client),
        ):
            result = mod.get__price_exaa_d_W26toNOW__eur_pro_mwh(dst_target)
        self.assertEqual(result, expected_dict(80.0))
        self.assertEqual(mock_client.query_day_ahead_prices.call_count, 1)

    def test_underscore_date_format_supported(self):
        t_start, _ = target_window("2026-12-23T00:00:00+01:00", 1)
        p_start = t_start - timedelta(days=1)
        xml = build_entsoe_xml(
            [
                {"seq": "1", "start": p_start, "end": t_start, "points": make_points(96, 90.0)},
            ]
        )
        mock_client = Mock()
        mock_client.query_day_ahead_prices.return_value = xml
        with (
            patch.object(mod, "load_dotenv"),
            patch.dict(os.environ, {"ENTSOE_API_KEY": "test-key"}),
            patch.object(mod, "EntsoeRawClient", return_value=mock_client),
        ):
            result = mod.get__price_sdac_d_1__eur_pro_mwh("2026_12_23T00:00:00+01:00")
        self.assertEqual(result, expected_dict(90.0))


if __name__ == "__main__":
    unittest.main()
