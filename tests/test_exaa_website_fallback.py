"""Offline tests for the EXAA website fallback when ENTSO-E EXAA prices are missing."""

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
SPEC = importlib.util.spec_from_file_location("compute_payload_exaa_mod", MODULE_PATH)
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


def expected_entsoe_dict(base: float) -> dict[int, float]:
    return {step: float(round(base + (step - 1) * 0.5, 4)) for step in range(1, 97)}


def expected_exaa_dict(base: float = 700.0) -> dict[int, float]:
    return {
        step: float(round(base + (step - 1) * 0.25, 4)) for step in range(1, 97)
    }


def target_window(target_start_str: str) -> tuple[pd.Timestamp, pd.Timestamp]:
    ts = pd.Timestamp(target_start_str)
    if ts.tzinfo is None:
        ts = ts.tz_localize("Europe/Berlin")
    day_berlin = ts.tz_convert("Europe/Berlin").normalize()
    return (
        day_berlin.tz_convert("UTC"),
        (day_berlin + timedelta(days=1)).tz_convert("UTC"),
    )


def exaa_q_items(base: float = 700.0) -> list[dict]:
    items: list[dict] = []
    for slot in range(96):
        hour = slot // 4 + 1
        quarter = slot % 4 + 1
        start_minutes = slot * 15
        end_minutes = start_minutes + 15
        start_text = f"{start_minutes // 60:02d}:{start_minutes % 60:02d}"
        end_text = f"{end_minutes // 60:02d}:{end_minutes % 60:02d}"
        items.append(
            {
                "Product": f"Q{hour:02d}_{quarter}",
                "ProductText": (
                    f"qEXA{hour:02d}_{quarter} ({start_text} - {end_text})"
                ),
                "Price": round(base + slot * 0.25, 4),
                "AuctionDay": "2026-12-22",
            }
        )
    return items


def exaa_get_mock(
    *,
    days: list[str] | None = None,
    q_items: list[dict] | None = None,
    fail_index: bool = False,
    fail_query: bool = False,
) -> Mock:
    available_days = ["2026-12-23", "2026-12-22"] if days is None else days
    items = exaa_q_items() if q_items is None else q_items

    def _get(url, params=None, timeout=None):
        if url != mod.EXAA_TRADING_RESULTS_URL:
            raise AssertionError(f"Unexpected URL: {url}")
        if params is None:
            if fail_index:
                return FakeResponse({"error": "unavailable"}, status_code=503)
            return FakeResponse(
                {"days": available_days, "regions": ["AT", "BE", "DE", "FR", "NL"]}
            )
        if fail_query:
            return FakeResponse({"error": "unavailable"}, status_code=503)
        if params.get("delivery_day") not in available_days:
            raise AssertionError(f"Unexpected delivery_day: {params}")
        return FakeResponse(
            {"auction_day": "2026-12-22", "data": {"q": items}}
        )

    return Mock(side_effect=_get)


class ExaaWebsiteFallbackTests(unittest.TestCase):
    TARGET_START = "2026-12-23T00:00:00+01:00"

    def _run(self, *, entsoe_xml, mock_get, fallback_series=None):
        mock_client = Mock()
        mock_client.query_day_ahead_prices.return_value = entsoe_xml
        buf = io.StringIO()
        with (
            contextlib.redirect_stdout(buf),
            patch.object(mod, "load_dotenv"),
            patch.dict(os.environ, {"ENTSOE_API_KEY": "test-key"}),
            patch.object(mod, "EntsoeRawClient", return_value=mock_client),
            patch.object(mod.requests, "get", mock_get),
        ):
            result = mod.get__price_exaa_d_W26toNOW__eur_pro_mwh(
                self.TARGET_START, fallback_series=fallback_series
            )
        return result, mock_client, buf.getvalue()

    def _run_error(self, *, entsoe_xml, mock_get):
        mock_client = Mock()
        mock_client.query_day_ahead_prices.return_value = entsoe_xml
        buf = io.StringIO()
        with (
            contextlib.redirect_stdout(buf),
            patch.object(mod, "load_dotenv"),
            patch.dict(os.environ, {"ENTSOE_API_KEY": "test-key"}),
            patch.object(mod, "EntsoeRawClient", return_value=mock_client),
            patch.object(mod.requests, "get", mock_get),
        ):
            with self.assertRaises(RuntimeError) as ctx:
                mod.get__price_exaa_d_W26toNOW__eur_pro_mwh(self.TARGET_START)
        return str(ctx.exception), buf.getvalue()

    def test_missing_exaa_sequence_uses_official_exaa_website(self):
        t_start, t_end = target_window(self.TARGET_START)
        xml = build_entsoe_xml(
            [{"seq": "1", "start": t_start, "end": t_end, "points": make_points(96, 999.0)}]
        )
        mock_get = exaa_get_mock()
        result, client, output = self._run(entsoe_xml=xml, mock_get=mock_get)

        self.assertEqual(result, expected_exaa_dict())
        self.assertEqual(client.query_day_ahead_prices.call_count, 1)
        self.assertEqual(mock_get.call_count, 2)
        first_call, second_call = mock_get.call_args_list
        self.assertEqual(first_call.args[0], mod.EXAA_TRADING_RESULTS_URL)
        self.assertIsNone(first_call.kwargs.get("params"))
        self.assertEqual(second_call.args[0], mod.EXAA_TRADING_RESULTS_URL)
        self.assertEqual(
            second_call.kwargs["params"],
            {"delivery_day": "2026-12-23", "market": "DE", "auction": "grey"},
        )
        self.assertIn("ENTSO-E wird", output)
        self.assertIn("Preissequenz fehlt oder ist unvollständig", output)
        self.assertIn("offizielle EXAA-Website", output)
        self.assertIn("market=DE", output)
        self.assertIn("auction=grey", output)
        self.assertIn("delivery_day=2026-12-23", output)
        self.assertIn("EXAA-WEBSITE FALLBACK AKTIV", output)

    def test_incomplete_entsoe_exaa_target_uses_exaa_website_before_prev_day(self):
        t_start, t_end = target_window(self.TARGET_START)
        p_start = t_start - timedelta(days=1)
        xml = build_entsoe_xml(
            [
                {"seq": "2", "start": p_start, "end": t_start, "points": make_points(96, 20.0)},
                {"seq": "2", "start": t_start, "end": t_end, "points": make_points(95, 200.0)},
            ]
        )
        mock_get = exaa_get_mock()
        result, client, output = self._run(entsoe_xml=xml, mock_get=mock_get)

        self.assertEqual(result, expected_exaa_dict())
        self.assertIn("EXAA-WEBSITE FALLBACK AKTIV", output)
        self.assertIn("NaNs=1", output)
        self.assertEqual(client.query_day_ahead_prices.call_count, 1)

    def test_entsoe_exception_uses_exaa_website(self):
        t_start, _ = target_window(self.TARGET_START)
        mock_client = Mock()
        mock_client.query_day_ahead_prices.side_effect = RuntimeError("ENTSO-E down")
        buf = io.StringIO()
        mock_get = exaa_get_mock()
        with (
            contextlib.redirect_stdout(buf),
            patch.object(mod, "load_dotenv"),
            patch.dict(os.environ, {"ENTSOE_API_KEY": "test-key"}),
            patch.object(mod, "EntsoeRawClient", return_value=mock_client),
            patch.object(mod.requests, "get", mock_get),
        ):
            result = mod.get__price_exaa_d_W26toNOW__eur_pro_mwh(self.TARGET_START)
        output = buf.getvalue()
        self.assertEqual(result, expected_exaa_dict())
        self.assertIn("ENTSO-E-Abruf fehlgeschlagen: ENTSO-E down", output)
        self.assertIn("offizielle EXAA-Website", output)

    def test_exaa_delivery_day_missing_uses_prev_day_entsoe(self):
        t_start, t_end = target_window(self.TARGET_START)
        p_start = t_start - timedelta(days=1)
        xml = build_entsoe_xml(
            [
                {"seq": "2", "start": p_start, "end": t_start, "points": make_points(96, 50.0)},
                {"seq": "2", "start": t_start, "end": t_end, "points": make_points(90, 200.0)},
            ]
        )
        mock_get = exaa_get_mock(days=["2026-12-22"])
        result, _, output = self._run(entsoe_xml=xml, mock_get=mock_get)

        self.assertEqual(result, expected_entsoe_dict(50.0))
        self.assertIn("EXAA-Website-Fallback fehlgeschlagen", output)
        self.assertIn("führt Liefertag 2026-12-23", output)
        self.assertIn("Vortag", output)

    def test_exaa_http_failure_uses_prev_day_entsoe(self):
        t_start, t_end = target_window(self.TARGET_START)
        p_start = t_start - timedelta(days=1)
        xml = build_entsoe_xml(
            [
                {"seq": "2", "start": p_start, "end": t_start, "points": make_points(96, 60.0)},
                {"seq": "2", "start": t_start, "end": t_end, "points": make_points(90, 200.0)},
            ]
        )
        mock_get = exaa_get_mock(fail_index=True)
        result, _, output = self._run(entsoe_xml=xml, mock_get=mock_get)

        self.assertEqual(result, expected_entsoe_dict(60.0))
        self.assertIn("EXAA-Website-Fallback fehlgeschlagen", output)
        self.assertIn("HTTP 503", output)
        self.assertIn("Vortag", output)

    def test_incomplete_exaa_quarter_series_uses_prev_day_entsoe(self):
        t_start, t_end = target_window(self.TARGET_START)
        p_start = t_start - timedelta(days=1)
        xml = build_entsoe_xml(
            [
                {"seq": "2", "start": p_start, "end": t_start, "points": make_points(96, 70.0)},
                {"seq": "2", "start": t_start, "end": t_end, "points": make_points(90, 200.0)},
            ]
        )
        mock_get = exaa_get_mock(q_items=exaa_q_items()[:-1])
        result, _, output = self._run(entsoe_xml=xml, mock_get=mock_get)

        self.assertEqual(result, expected_entsoe_dict(70.0))
        self.assertIn("EXAA-Website-Fallback fehlgeschlagen", output)
        self.assertIn("nur 95 von 96", output)

    def test_both_sources_fail_raises_runtime_error_with_details(self):
        t_start, t_end = target_window(self.TARGET_START)
        xml = build_entsoe_xml(
            [{"seq": "2", "start": t_start, "end": t_end, "points": make_points(50, 200.0)}]
        )
        mock_get = exaa_get_mock(fail_query=True)
        message, _ = self._run_error(entsoe_xml=xml, mock_get=mock_get)

        self.assertIn("Unvollständige 96er-Serie", message)
        self.assertIn("EXAA-Website-Fallback fehlgeschlagen", message)
        self.assertIn("HTTP 503", message)

    def test_fallback_series_used_after_exaa_fallback_fails(self):
        t_start, t_end = target_window(self.TARGET_START)
        idx = pd.date_range(t_start, t_end, freq="15min", tz="UTC", inclusive="left")
        fb = pd.Series([float(500 + i) for i in range(96)], index=idx)
        xml_empty = build_entsoe_xml([])
        mock_get = exaa_get_mock(fail_query=True)
        result, _, output = self._run(
            entsoe_xml=xml_empty, mock_get=mock_get, fallback_series=fb
        )

        self.assertEqual(result, {i + 1: float(500 + i) for i in range(96)})
        self.assertIn("nutze fallback_series", output)


class ExaaWebsiteParserTests(unittest.TestCase):
    def test_parses_quarter_hour_items_in_slot_order(self):
        items = list(reversed(exaa_q_items(base=100.0)))
        values = mod._parse_exaa_quarter_hour_items(items)
        self.assertEqual(len(values), 96)
        self.assertAlmostEqual(values[0], 100.0)
        self.assertAlmostEqual(values[-1], 100.0 + 95 * 0.25)

    def test_falls_back_to_product_text_when_product_code_is_missing(self):
        items = exaa_q_items(base=100.0)
        for item in items:
            item.pop("Product")
        values = mod._parse_exaa_quarter_hour_items(items)
        self.assertEqual(len(values), 96)
        self.assertAlmostEqual(values[0], 100.0)

    def test_non_numeric_price_becomes_nan(self):
        items = exaa_q_items(base=100.0)
        items[3]["Price"] = "not-a-number"
        values = mod._parse_exaa_quarter_hour_items(items)
        self.assertTrue(pd.isna(values[3]))


if __name__ == "__main__":
    unittest.main()
