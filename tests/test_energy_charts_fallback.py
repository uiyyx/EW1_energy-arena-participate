"""Offline tests for the Energy-Charts fallback when ENTSO-E SDAC prices are missing."""

import contextlib
from datetime import timedelta
import importlib.util
import io
import os
from pathlib import Path
import unittest
from unittest.mock import Mock, patch

import pandas as pd
import requests


MODULE_PATH = Path(__file__).resolve().parent.parent / "02_compute_payload.py"
SPEC = importlib.util.spec_from_file_location("compute_payload_ec_mod", MODULE_PATH)
assert SPEC is not None and SPEC.loader is not None
mod = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(mod)


NS = "urn:iec62325.351:tc57wg16:451-3:publicationdocument:7:3"


class FakeResponse:
    def __init__(self, payload, status_code=200):
        self._payload = payload
        self.status_code = status_code

    def raise_for_status(self):
        if self.status_code >= 400:
            raise requests.HTTPError(f"HTTP {self.status_code}")

    def json(self):
        if isinstance(self._payload, Exception):
            raise self._payload
        return self._payload


def build_entsoe_xml(periods: list[dict]) -> bytes:
    ts_blocks: list[str] = []
    for p in periods:
        seq = p["seq"]
        start_str = p["start"].tz_convert("UTC").strftime("%Y-%m-%dT%H:%MZ")
        end_str = p["end"].tz_convert("UTC").strftime("%Y-%m-%dT%H:%MZ")
        pts_xml = "".join(
            f"<Point><position>{pos}</position><price.amount>{val}</price.amount></Point>"
            for pos, val in p["points"]
        )
        ts_blocks.append(
            "<TimeSeries>"
            f"<classificationSequence_AttributeInstanceComponent.position>{seq}"
            "</classificationSequence_AttributeInstanceComponent.position>"
            "<Period>"
            f"<timeInterval><start>{start_str}</start><end>{end_str}</end></timeInterval>"
            f"<resolution>PT15M</resolution>{pts_xml}"
            "</Period>"
            "</TimeSeries>"
        )
    xml = (
        '<?xml version="1.0" encoding="UTF-8"?>'
        f'<Publication_MarketDocument xmlns="{NS}">'
        f'{"".join(ts_blocks)}'
        "</Publication_MarketDocument>"
    )
    return xml.encode("utf-8")


def make_points(count: int, base: float) -> list[tuple[int, float]]:
    return [(i + 1, round(base + i * 0.5, 4)) for i in range(count)]


def expected_dict(base: float) -> dict[int, float]:
    return {step: float(round(base + (step - 1) * 0.5, 4)) for step in range(1, 97)}


def target_window(target_start_str: str, offset_days: int) -> tuple[pd.Timestamp, pd.Timestamp]:
    ts = pd.Timestamp(target_start_str)
    if ts.tzinfo is None:
        ts = ts.tz_localize("Europe/Berlin")
    if offset_days == 0:
        day_berlin = ts.tz_convert("Europe/Berlin").normalize()
        return (
            day_berlin.tz_convert("UTC"),
            (day_berlin + timedelta(days=1)).tz_convert("UTC"),
        )
    start_utc = (ts - timedelta(days=offset_days)).tz_convert("UTC")
    return start_utc, start_utc + timedelta(days=1)


FUNCTIONS = [
    ("SDAC D-7", mod.get__price_sdac_d_7__eur_pro_mwh, "1", 7),
    ("SDAC D-2", mod.get__price_sdac_d_2__eur_pro_mwh, "1", 2),
    ("SDAC D-1", mod.get__price_sdac_d_1__eur_pro_mwh, "1", 1),
]


def ec_payload_for_idx(idx: pd.DatetimeIndex, base: float = 500.0) -> dict:
    return {
        "unix_seconds": [int(ts.timestamp()) for ts in idx],
        "price": [round(base + i * 0.25, 4) for i in range(len(idx))],
    }


def expected_ec_dict(base: float = 500.0) -> dict[int, float]:
    return {step: float(round(base + (step - 1) * 0.25, 4)) for step in range(1, 97)}


class EnergyChartsFallbackTests(unittest.TestCase):
    TARGET_START = "2026-12-23T00:00:00+01:00"

    def _run(self, fn, *, entsoe_xml, ec_response=None, ec_side_effect=None, target_start=None):
        mock_client = Mock()
        mock_client.query_day_ahead_prices.return_value = entsoe_xml
        if ec_side_effect is not None:
            mock_get = Mock(side_effect=ec_side_effect)
        else:
            mock_get = Mock(return_value=ec_response)
        buf = io.StringIO()
        with (
            contextlib.redirect_stdout(buf),
            patch.object(mod, "load_dotenv"),
            patch.dict(os.environ, {"ENTSOE_API_KEY": "test-key"}),
            patch.object(mod, "EntsoeRawClient", return_value=mock_client),
            patch.object(mod.requests, "get", mock_get),
        ):
            result = fn(target_start or self.TARGET_START)
        return result, mock_client, mock_get, buf.getvalue()

    def test_missing_sequence_in_entsoe_uses_energy_charts_for_sdac(self):
        for label, fn, seq, offset in FUNCTIONS:
            with self.subTest(label=label):
                t_start, t_end = target_window(self.TARGET_START, offset)
                idx = pd.date_range(t_start, t_end, freq="15min", tz="UTC", inclusive="left")
                other_seq = "2" if seq == "1" else "1"
                # ENTSO-E only contains the other market sequence for the target day.
                xml = build_entsoe_xml(
                    [{"seq": other_seq, "start": t_start, "end": t_end, "points": make_points(96, 999.0)}]
                )
                result, client, mock_get, output = self._run(
                    fn, entsoe_xml=xml, ec_response=FakeResponse(ec_payload_for_idx(idx))
                )

                self.assertEqual(result, expected_ec_dict())
                self.assertEqual(mock_get.call_count, 1)
                args, kwargs = mock_get.call_args
                self.assertEqual(args[0], "https://api.energy-charts.info/price")
                self.assertEqual(kwargs["params"]["bzn"], "DE-LU")
                self.assertEqual(client.query_day_ahead_prices.call_count, 1)

                # User-facing explanation: why ENTSO-E was skipped and the new source.
                self.assertIn("ENTSO-E wird", output)
                self.assertIn("Preissequenz fehlt oder ist unvollständig", output)
                self.assertIn("Energy-Charts API (Fraunhofer ISE)", output)
                self.assertIn("bzn=DE-LU", output)
                self.assertIn("ENERGY-CHARTS FALLBACK AKTIV", output)

    def test_incomplete_entsoe_target_uses_energy_charts_before_prev_day(self):
        for label, fn, seq, offset in FUNCTIONS:
            with self.subTest(label=label):
                t_start, t_end = target_window(self.TARGET_START, offset)
                p_start = t_start - timedelta(days=1)
                idx = pd.date_range(t_start, t_end, freq="15min", tz="UTC", inclusive="left")
                xml = build_entsoe_xml(
                    [
                        {"seq": seq, "start": p_start, "end": t_start, "points": make_points(96, 20.0)},
                        {"seq": seq, "start": t_start, "end": t_end, "points": make_points(95, 200.0)},
                    ]
                )
                result, client, _, output = self._run(
                    fn, entsoe_xml=xml, ec_response=FakeResponse(ec_payload_for_idx(idx))
                )
                self.assertEqual(result, expected_ec_dict())
                self.assertIn("ENERGY-CHARTS FALLBACK AKTIV", output)
                self.assertIn("NaNs=1", output)
                self.assertEqual(client.query_day_ahead_prices.call_count, 1)

    def test_entsoe_request_exception_falls_back_to_energy_charts(self):
        for label, fn, seq, offset in FUNCTIONS:
            with self.subTest(label=label):
                t_start, t_end = target_window(self.TARGET_START, offset)
                idx = pd.date_range(t_start, t_end, freq="15min", tz="UTC", inclusive="left")
                mock_get = Mock(return_value=FakeResponse(ec_payload_for_idx(idx)))
                mock_client = Mock()
                mock_client.query_day_ahead_prices.side_effect = RuntimeError("ENTSO-E down")
                buf = io.StringIO()
                with (
                    contextlib.redirect_stdout(buf),
                    patch.object(mod, "load_dotenv"),
                    patch.dict(os.environ, {"ENTSOE_API_KEY": "test-key"}),
                    patch.object(mod, "EntsoeRawClient", return_value=mock_client),
                    patch.object(mod.requests, "get", mock_get),
                ):
                    result = fn(self.TARGET_START)
                output = buf.getvalue()
                self.assertEqual(result, expected_ec_dict())
                self.assertIn("ENTSO-E-Abruf fehlgeschlagen: ENTSO-E down", output)
                self.assertIn("Energy-Charts API (Fraunhofer ISE)", output)

    def test_energy_charts_http_failure_uses_prev_day_entsoe(self):
        for label, fn, seq, offset in FUNCTIONS:
            with self.subTest(label=label):
                t_start, t_end = target_window(self.TARGET_START, offset)
                p_start = t_start - timedelta(days=1)
                xml = build_entsoe_xml(
                    [
                        {"seq": seq, "start": p_start, "end": t_start, "points": make_points(96, 50.0)},
                        {"seq": seq, "start": t_start, "end": t_end, "points": make_points(90, 200.0)},
                    ]
                )
                result, _, _, output = self._run(
                    fn,
                    entsoe_xml=xml,
                    ec_response=FakeResponse({"error": "unavailable"}, status_code=503),
                )
                self.assertEqual(result, expected_dict(50.0))
                self.assertIn("Energy-Charts-Fallback fehlgeschlagen", output)
                self.assertIn("HTTP 503", output)
                self.assertIn("Vortag", output)

    def test_incomplete_energy_charts_series_uses_prev_day_entsoe(self):
        for label, fn, seq, offset in FUNCTIONS:
            with self.subTest(label=label):
                t_start, t_end = target_window(self.TARGET_START, offset)
                p_start = t_start - timedelta(days=1)
                idx = pd.date_range(t_start, t_end, freq="15min", tz="UTC", inclusive="left")
                xml = build_entsoe_xml(
                    [
                        {"seq": seq, "start": p_start, "end": t_start, "points": make_points(96, 60.0)},
                    ]
                )
                payload = ec_payload_for_idx(idx)
                payload["price"][5] = None
                result, _, _, output = self._run(
                    fn, entsoe_xml=xml, ec_response=FakeResponse(payload)
                )
                self.assertEqual(result, expected_dict(60.0))
                self.assertIn("Energy-Charts-Fallback fehlgeschlagen", output)
                self.assertIn("NaNs=1", output)

    def test_both_sources_fail_raises_runtime_error_with_details(self):
        for label, fn, seq, offset in FUNCTIONS:
            with self.subTest(label=label):
                t_start, t_end = target_window(self.TARGET_START, offset)
                xml = build_entsoe_xml(
                    [
                        {"seq": seq, "start": t_start, "end": t_end, "points": make_points(50, 200.0)},
                    ]
                )
                with self.assertRaises(RuntimeError) as ctx:
                    self._run(
                        fn,
                        entsoe_xml=xml,
                        ec_response=FakeResponse({"error": "unavailable"}, status_code=503),
                    )
                message = str(ctx.exception)
                self.assertIn("Unvollständige 96er-Serie", message)
                self.assertIn("Energy-Charts-Fallback fehlgeschlagen", message)
                self.assertIn("HTTP 503", message)

    def test_fallback_series_used_after_entsoe_and_energy_charts_fail(self):
        t_start, t_end = target_window(self.TARGET_START, 1)
        idx = pd.date_range(t_start, t_end, freq="15min", tz="UTC", inclusive="left")
        fb = pd.Series([float(500 + i) for i in range(96)], index=idx)
        xml_empty = build_entsoe_xml([])
        mock_client = Mock()
        mock_client.query_day_ahead_prices.return_value = xml_empty
        buf = io.StringIO()
        with (
            contextlib.redirect_stdout(buf),
            patch.object(mod, "load_dotenv"),
            patch.dict(os.environ, {"ENTSOE_API_KEY": "test-key"}),
            patch.object(mod, "EntsoeRawClient", return_value=mock_client),
            patch.object(
                mod.requests,
                "get",
                Mock(return_value=FakeResponse({"error": "unavailable"}, status_code=503)),
            ),
        ):
            result = mod.get__price_sdac_d_1__eur_pro_mwh(self.TARGET_START, fallback_series=fb)
        self.assertEqual(result, {i + 1: float(500 + i) for i in range(96)})
        self.assertIn("nutze fallback_series", buf.getvalue())


class EnergyChartsParserTests(unittest.TestCase):
    def setUp(self):
        self.t_start = pd.Timestamp("2026-12-22 23:00", tz="UTC")
        self.t_end = self.t_start + timedelta(days=1)
        self.idx = pd.date_range(
            self.t_start, self.t_end, freq="15min", tz="UTC", inclusive="left"
        )

    def _call(self, payload, status_code=200):
        with patch.object(
            mod.requests,
            "get",
            Mock(return_value=FakeResponse(payload, status_code=status_code)),
        ) as mock_get:
            series = mod._fetch_energy_charts_day_ahead_96(
                market_name="SDAC",
                target_start_utc=self.t_start,
                target_end_utc=self.t_end,
                idx_96_utc=self.idx,
            )
        return series, mock_get

    def test_parses_unix_seconds_and_price_arrays(self):
        series, mock_get = self._call(ec_payload_for_idx(self.idx, base=100.0))
        self.assertEqual(len(series), 96)
        self.assertFalse(series.isna().any())
        self.assertAlmostEqual(float(series.iloc[0]), 100.0)
        self.assertAlmostEqual(float(series.iloc[-1]), 100.0 + 95 * 0.25)
        params = mock_get.call_args.kwargs["params"]
        self.assertEqual(params["bzn"], "DE-LU")
        # Requests one day around the target window to cover the UTC conversion.
        self.assertEqual(params["start"], "2026-12-21")
        self.assertEqual(params["end"], "2026-12-24")
        self.assertEqual(mock_get.call_args.kwargs["timeout"], 30.0)

    def test_mismatched_array_lengths_raise_value_error(self):
        payload = {"unix_seconds": [1, 2], "price": [1.0]}
        with self.assertRaisesRegex(ValueError, "unterschiedliche Längen"):
            self._call(payload)

    def test_missing_arrays_raise_value_error(self):
        for payload in ({}, {"unix_seconds": []}, {"price": []}):
            with self.subTest(payload=payload):
                with self.assertRaisesRegex(ValueError, "unix_seconds.*price"):
                    self._call(payload)

    def test_empty_price_sequence_raises_value_error(self):
        with self.assertRaisesRegex(ValueError, "leere Preissequenz"):
            self._call({"unix_seconds": [], "price": []})

    def test_http_error_is_raised(self):
        with self.assertRaises(requests.HTTPError):
            self._call({"error": "down"}, status_code=503)

    def test_non_numeric_prices_become_nan(self):
        payload = ec_payload_for_idx(self.idx, base=100.0)
        payload["price"][3] = "not-a-number"
        series, _ = self._call(payload)
        self.assertTrue(pd.isna(series.iloc[3]))
        self.assertEqual(int(series.isna().sum()), 1)

    def test_wrong_timestamps_leave_missing_values(self):
        payload = ec_payload_for_idx(self.idx[:-1], base=100.0)
        series, _ = self._call(payload)
        self.assertEqual(len(series), 96)
        self.assertTrue(pd.isna(series.iloc[-1]))


if __name__ == "__main__":
    unittest.main()
