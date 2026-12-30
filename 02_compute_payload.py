import argparse
import json
from pathlib import Path
from types import SimpleNamespace
from datetime import date, datetime
import re
import pandas as pd
from datetime import timedelta
import os
import xml.etree.ElementTree as ET
from dotenv import load_dotenv
from entsoe import EntsoeRawClient
import yfinance as yf
import bz2
from urllib.parse import quote, urljoin
import numpy as np
import requests
import xarray as xr
import xarray as xr
import cfgrib
import shutil
import math


def parse_args() -> argparse.Namespace:
  parser = argparse.ArgumentParser(
      description="Berechnet die Payload für einen Zielzeitpunkt."
  )
  parser.add_argument(
      "--target_start",
      type=str,
      required=True,
      help="Zielzeitpunkt im ISO-Format",
  )
  parser.add_argument(
      "--challenge_id",
      type=str,
      required=True,
      help="ID der Challenge",
  )
  parser.add_argument(
      "--save_payload",
      type=Path,
      required=True,
      help="Zieldateipfad für die Payload-JSON",
  )
  parser.add_argument(
      "--coeffs",
      type=Path,
      required=True,
      help="Pfad zur JSON-Datei mit den Modellkoeffizienten",
  )
  parser.add_argument(
      "--target",
      type=Path,
      required=True,
      help="enthält die target-submission-info",
  )
  return parser.parse_args()


def main() -> None:
    # TODO TESTING
    """
    args = SimpleNamespace(
    target_start="2026-12-05T00:00:00+01:00",
    challenge_id="2",
    save_payload=Path("payloads/payload_Target_2__2026-12-05_S1.json"),
    coeffs=Path("21_REG_final_models_coefficients.json"),
    target="payload_Target_2__2026-12-05_S1")
    """
    
    
    args = parse_args()

    print("\n### 02_compute_payload.py is triggered with the following information:")

    print(f"target_start: {args.target_start}")
    print(f"challenge_id: {args.challenge_id}")
    print(f"save_payload: {args.save_payload}")
    print(f"coeffs:       {args.coeffs}")
    print(f"target:       {args.target}")

    coeffs_data = json.loads(args.coeffs.read_text(encoding="utf-8"))
    print(f"Geladene Modelle in coeffs: {list(coeffs_data.keys())}")

    # initial, "empty" generation of the payload dict
    payload = {
    "challenge_id": args.challenge_id,
    "target_start": args.target_start,
    #"available_models": list(coeffs_data.keys()),
    "values": []
    }
 
    # 1 load the coefficients
    coeffs = json.loads(args.coeffs.read_text(encoding="utf-8"))
    print(f"Geladene Modelle in coeffs: {list(coeffs_data.keys())}")

    # 2 distiguish the model type to use
    slot_code = str(args.target)[-2:]

    if slot_code in {"S1", "S2", "S3", "S4", "S5", "S6", "S7", }:
      selected_model = "M1__S1-8__V7_Gas*Gas"
    elif slot_code == "S8":
      selected_model = "M3__S8__all_in_3"
    else:
      raise ValueError(
          f"Unbekannter Slot '{slot_code}' in target='{args.target}'"
      )

    # user feedback
    payload["selected_model"] = selected_model
    print(f"Slot: {slot_code} -> Modell: {selected_model}")

    # cut coefficients to the needed ones ##########################################################___#############################
    if selected_model == "M1__S1-8__V7_Gas*Gas":
        coeffs = coeffs["M1__S1-8__V7_Gas*Gas"]
        values = {k: 0 for k in coeffs}

        # 'const'
        values["const"] = get__const()

        # 'price_sdac_d-7__eur_pro_mwh'
        values["price_sdac_d-7__eur_pro_mwh"] = get__price_sdac_d_7__eur_pro_mwh(args.target_start)

        # 'time_since_midnight__minutes'
        values["time_since_midnight__minutes"] = get__time_since_midnight__minutes()

        # get dwd_data
        target_folder_name = get_dwd_forcast(args.target_start, slot_code)

        # 'sun_is_rising__dummy'
        values["sun_is_rising__dummy"] = get__sun_is_rising__dummy()

        # 'sun_is_falling__dummy'
        values["sun_is_falling__dummy"] = get__sun_is_falling__dummy()

        # 'sun_is_rising__dummy___X___solar_global__W_pro_qm'
        values["sun_is_rising__dummy___X__solar_global__W_pro_qm"] = (
            get__sun_is_rising__dummy___X__solar_global__W_pro_qm(
                target_folder_name,
                values,
                args.target_start,
                slot_code,
                    )
                )
        # 'sun_is_falling__dummy___X___solar_global__W_pro_qm2'
        values["sun_is_falling__dummy___X__solar_global__W_pro_qm2"] = (
            get__sun_is_falling__dummy___X__solar_global__W_pro_qm2(
                    target_folder_name,
                    values,
                    args.target_start,
                    slot_code,
                )
            )
        # 'wind_ges__m_pro_s'
        values["wind_ges__m_pro_s"] = get__wind_ges__m_pro_s(target_folder_name, args.target_start, slot_code)

        # get the weekday dummys
        weekday_names = [
        "Monday",
        "Tuesday",
        "Wednesday",
        "Thursday",
        "Friday",
        "Saturday",
        ]

        for day in range(6):
            key = f"is_{weekday_names[day]}__dummy"
            values[key] = get__weekday__dummy(args.target, day)

        # 't2m_gradCelsius'
        values["t2m_gradCelsius"] = get__t2m_gradCelsius(target_folder_name, args.target, slot_code)

        # 'ttfexp2_price_eur_mwh2'
        values["ttfexp2_price_eur_mwh2"] = get__ttfexp2_price_eur_mwh2()

        # payload berechnen und speichern
        # payload berechnen und speichern
        compute_and_save_payload(
            payload=payload,
            coeffs=coeffs,
            values=values,
            save_path=args.save_payload,
        )
        x=1
      ##########################################################################################____##################
    elif selected_model == "M3__S8__all_in_3":
        coeffs = coeffs["M3__S8__all_in_3"]
        values = {k: 0 for k in coeffs}

        # 'const'
        values["const"] = get__const()

        # 'price_sdac_d-7__eur_pro_mwh'
        values["price_sdac_d-7__eur_pro_mwh"] = get__price_sdac_d_7__eur_pro_mwh(args.target_start)

        # 'price_sdac_d-2__eur_pro_mwh'
        values["price_sdac_d-2__eur_pro_mwh"] = get__price_sdac_d_2__eur_pro_mwh(args.target_start)

        # 'price_sdac_d-1__eur_pro_mwh'
        values["price_sdac_d-1__eur_pro_mwh"] = get__price_sdac_d_1__eur_pro_mwh(args.target_start)

        # "price_exaa_d_W26toNOW_eur_pro_mwh"
        values["price_exaa_d_W26toNOW__eur_pro_mwh"] = get__price_exaa_d_W26toNOW__eur_pro_mwh(args.target_start)

        # 'time_since_midnight__minutes'
        values["time_since_midnight__minutes"] = get__time_since_midnight__minutes()

        # get dwd_data
        target_folder_name = get_dwd_forcast(args.target_start, slot_code)

        # 'sun_is_rising__dummy'
        values["sun_is_rising__dummy"] = get__sun_is_rising__dummy()

        # 'sun_is_falling__dummy'
        values["sun_is_falling__dummy"] = get__sun_is_falling__dummy()

        # 'sun_is_rising__dummy___X___solar_global__W_pro_qm'
        values["sun_is_rising__dummy___X__solar_global__W_pro_qm"] = (
            get__sun_is_rising__dummy___X__solar_global__W_pro_qm(
                target_folder_name,
                values,
                args.target_start,
                slot_code,
                    )
                )
        # 'sun_is_falling__dummy___X___solar_global__W_pro_qm2'
        values["sun_is_falling__dummy___X__solar_global__W_pro_qm2"] = (
            get__sun_is_falling__dummy___X__solar_global__W_pro_qm2(
                    target_folder_name,
                    values,
                    args.target_start,
                    slot_code,
                )
            )
        # 'wind_ges__m_pro_s'
        values["wind_ges__m_pro_s"] = get__wind_ges__m_pro_s(target_folder_name, args.target_start, slot_code)

        # load forcast
        values["load_forecast_mw"] = get__load_forcasted__mw(target_folder_name, args.target_start, slot_code)

        # 't2m_gradCelsius'
        values["t2m_gradCelsius"] = get__t2m_gradCelsius(target_folder_name, args.target, slot_code)

        # 'ttfexp2_price_eur_mwh2'
        values["ttfexp2_price_eur_mwh2"] = get__ttfexp2_price_eur_mwh2()

        # LAST PART -> SAVE
        # payload berechnen und speichern
        # payload berechnen und speichern
        compute_and_save_payload(
            payload=payload,
            coeffs=coeffs,
            values=values,
            save_path=args.save_payload,
        )

    # 3 download needed data
    # 4 for every 96 time steps, beginning from 1st to 96th: compute the forecast and append to payload["values"]  



    # saves the payload
    args.save_payload.parent.mkdir(parents=True, exist_ok=True)
    args.save_payload.write_text(
        json.dumps(payload, indent=2), encoding="utf-8"
    )
    print(f"Gespeichert nach: {args.save_payload}")

def get__const():
  print("get__const")
  return 1


def _extract_pt15m_prices_from_xml(
    xml_bytes: bytes,
    seq: str,
) -> dict[pd.Timestamp, float]:
  """Extrahiert PT15M-Preise für die angegebene classificationSequence (seq)."""
  root = ET.fromstring(xml_bytes)
  ns = {"ns": root.tag.split("}")[0].strip("{")} if "}" in root.tag else {}

  rows: dict[pd.Timestamp, float] = {}
  for ts in root.findall(".//ns:TimeSeries", ns):
    ts_seq = (
        ts.findtext(
            ".//ns:classificationSequence_AttributeInstanceComponent.position",
            namespaces=ns,
        )
        or "1"
    )
    if ts_seq != seq:
      continue
    curve_type = (ts.findtext("ns:curveType", namespaces=ns) or "").strip()
    for period in ts.findall(".//ns:Period", ns):
      if period.findtext("ns:resolution", namespaces=ns) != "PT15M":
        continue
      t0_raw = period.findtext("ns:timeInterval/ns:start", namespaces=ns)
      if not t0_raw:
        continue
      t0 = pd.Timestamp(t0_raw).tz_convert("UTC")
      period_rows: dict[pd.Timestamp, float] = {}
      for pt in period.findall("ns:Point", ns):
        pos_txt = pt.findtext("ns:position", namespaces=ns)
        val_txt = pt.findtext("ns:price.amount", namespaces=ns)
        if pos_txt is None or val_txt is None:
          continue
        pos = int(pos_txt) - 1
        ts_pt = t0 + pos * timedelta(minutes=15)
        if ts_pt not in period_rows:
          period_rows[ts_pt] = float(val_txt)

      if not period_rows:
        continue

      # Bei ENTSO-E curveType=A03 dürfen aufeinanderfolgende identische Preise
      # ausgelassen sein -> nur innerhalb des expliziten Period-Intervalls ffill.
      if curve_type == "A03":
        t_end_raw = period.findtext("ns:timeInterval/ns:end", namespaces=ns)
        if t_end_raw:
          t_end = pd.Timestamp(t_end_raw).tz_convert("UTC")
          period_idx = pd.date_range(
              t0, t_end, freq="15min", tz="UTC", inclusive="left"
          )
          s_period = (
              pd.Series(period_rows, dtype="float64")
              .sort_index()
              .reindex(period_idx)
              .ffill()
          )
          for ts_pt, val in s_period.items():
            if pd.notna(val) and ts_pt not in rows:
              rows[ts_pt] = float(val)
          continue

      for ts_pt, val in period_rows.items():
        if ts_pt not in rows:
          rows[ts_pt] = val

  return rows


def _slice_complete_96_series(
    rows: dict[pd.Timestamp, float],
    idx_utc: pd.DatetimeIndex,
) -> tuple[pd.Series, bool]:
  """Schneidet rows auf idx_utc zu und prüft auf exakt 96 gültige Werte."""
  if not rows:
    return pd.Series(index=idx_utc, dtype="float64"), False
  s_all = pd.Series(rows, dtype="float64").sort_index()
  s_all = s_all[~s_all.index.duplicated(keep="first")]
  s_day = s_all.reindex(idx_utc)
  is_complete = len(s_day) == 96 and not s_day.isna().any()
  return s_day, is_complete


ENERGY_CHARTS_PRICE_URL = "https://api.energy-charts.info/price"
ENERGY_CHARTS_BZN_DEFAULTS = {
    "SDAC": "DE-LU",
}

EXAA_TRADING_RESULTS_URL = "https://www.exaa.at/data/trading-results"
EXAA_MARKET = "DE"
EXAA_AUCTION = "grey"
_EXAA_Q_PRODUCT_RE = re.compile(r"^Q(\d{1,2})_([1-4])$")
_EXAA_Q_TEXT_RE = re.compile(r"\((\d{1,2}):(\d{2})\s*-\s*(\d{1,2}):(\d{2})\)")


def _resolve_energy_charts_bzn(market_name: str) -> str:
  """Liefert die Energy-Charts-Bidding-Zone (bzn) für einen Marktnamen."""
  key = str(market_name).strip().upper()
  if key not in ENERGY_CHARTS_BZN_DEFAULTS:
    raise ValueError(
        f"Unbekannter Markt für Energy-Charts-Fallback: {market_name!r}"
    )
  # Optional per Umgebungsvariable überschreibbar, z. B. ENERGY_CHARTS_BZN_EXAA=AT
  override = os.getenv(f"ENERGY_CHARTS_BZN_{key}", "").strip()
  return override or ENERGY_CHARTS_BZN_DEFAULTS[key]


def _series_gap_reason(series: pd.Series) -> str:
  """Beschreibt, warum eine 96er-Tagesreihe als unvollständig gilt."""
  if len(series) != 96:
    return f"Länge={len(series)} statt 96"
  missing = int(series.isna().sum())
  if missing:
    return f"NaNs={missing}"
  return "unvollständig"


def _fetch_energy_charts_day_ahead_96(
    *,
    market_name: str,
    target_start_utc: pd.Timestamp,
    target_end_utc: pd.Timestamp,
    idx_96_utc: pd.DatetimeIndex,
    timeout: float = 30.0,
) -> pd.Series:
  """Lädt Day-Ahead-Preise für das Ziel-Zeitfenster von der Energy-Charts API.

  Endpoint: https://api.energy-charts.info/price?bzn=DE-LU&start=...&end=...
  Antwort: zwei synchronisierte Arrays `unix_seconds` und `price` (EUR/MWh).
  Die Serie wird auf `idx_96_utc` (96 Viertelstunden in UTC) ausgerichtet.
  """
  bzn = _resolve_energy_charts_bzn(market_name)
  # Etwas breiter anfragen, damit der lokale Berliner Kalendertag (der in UTC
  # bis 23:00 des Vortags zurückreicht) vollständig abgedeckt ist.
  start_date = (target_start_utc - timedelta(days=1)).date()
  end_date = (target_end_utc + timedelta(days=1)).date()
  params = {
      "bzn": bzn,
      "start": start_date.isoformat(),
      "end": end_date.isoformat(),
  }
  response = requests.get(ENERGY_CHARTS_PRICE_URL, params=params, timeout=timeout)
  response.raise_for_status()
  try:
    data = response.json()
  except ValueError as exc:
    raise ValueError(
        "Energy-Charts API lieferte keine gültige JSON-Antwort "
        f"(HTTP {getattr(response, 'status_code', '?')})."
    ) from exc

  if not isinstance(data, dict):
    raise ValueError("Energy-Charts API lieferte ein unerwartetes JSON-Format.")

  unix_seconds = data.get("unix_seconds")
  prices = data.get("price")
  if not isinstance(unix_seconds, list) or not isinstance(prices, list):
    raise ValueError(
        "Energy-Charts API Antwort enthält nicht die Arrays "
        "'unix_seconds' und 'price'."
    )
  if len(unix_seconds) != len(prices):
    raise ValueError(
        "Energy-Charts API: 'unix_seconds' und 'price' haben unterschiedliche "
        f"Längen ({len(unix_seconds)} vs. {len(prices)})."
    )
  if not unix_seconds:
    raise ValueError("Energy-Charts API lieferte eine leere Preissequenz.")

  timestamps = pd.to_datetime(unix_seconds, unit="s", utc=True)
  values = pd.to_numeric(pd.Series(prices), errors="coerce").to_numpy(dtype=float)
  series_all = pd.Series(values, index=timestamps, dtype="float64")
  series_all = (
      series_all[~series_all.index.duplicated(keep="first")]
      .sort_index()
  )
  return series_all.reindex(idx_96_utc)


def _get_energy_charts_fallback_96(
    *,
    label: str,
    market_name: str,
    target_label: str,
    reason: str,
    target_start_utc: pd.Timestamp,
    target_end_utc: pd.Timestamp,
    idx_96_utc: pd.DatetimeIndex,
) -> pd.Series:
  """Holt eine vollständige 96er-Serie von Energy-Charts und loggt die Quelle."""
  bzn = _resolve_energy_charts_bzn(market_name)
  start_date = (target_start_utc - timedelta(days=1)).date()
  end_date = (target_end_utc + timedelta(days=1)).date()
  print(
      f"[{label}] ENTSO-E wird für {target_label} nicht genutzt: {reason}. "
      f"Frage Energy-Charts API (Fraunhofer ISE) ab: bzn={bzn}, "
      f"start={start_date}, end={end_date}."
  )
  series = _fetch_energy_charts_day_ahead_96(
      market_name=market_name,
      target_start_utc=target_start_utc,
      target_end_utc=target_end_utc,
      idx_96_utc=idx_96_utc,
  )
  if len(series) != 96 or series.isna().any():
    raise ValueError(
        "Energy-Charts lieferte keine vollständige 96er-Serie für "
        f"{target_label} ({_series_gap_reason(series)})."
    )
  print(
      f"[{label}] ENERGY-CHARTS FALLBACK AKTIV: nutze 96 {market_name}-Werte "
      f"für {target_label} von der Energy-Charts API (Fraunhofer ISE, "
      f"bzn={bzn}) statt von ENTSO-E."
  )
  return series


def _exaa_quarter_slot(item: dict) -> int:
  """Liefert den 0-basierten 15-Minuten-Slot eines EXAA-Viertelstundenprodukts."""
  product = str(item.get("Product", "")).strip().upper()
  match = _EXAA_Q_PRODUCT_RE.match(product)
  if match:
    hour = int(match.group(1))
    quarter = int(match.group(2))
    slot = (hour - 1) * 4 + (quarter - 1)
    if 0 <= slot < 96:
      return slot
  text = str(item.get("ProductText", ""))
  match = _EXAA_Q_TEXT_RE.search(text)
  if match:
    hour = int(match.group(1))
    minute = int(match.group(2))
    slot = (hour * 60 + minute) // 15
    if 0 <= slot < 96:
      return slot
  raise ValueError(f"EXAA-Viertelstundenprodukt nicht erkennbar: {item!r}")


def _parse_exaa_quarter_hour_items(items: list) -> list[float]:
  """Ordnet EXAA-Viertelstundenprodukte den 96 Slots zu und prüft Vollständigkeit."""
  if not isinstance(items, list) or not items:
    raise ValueError("EXAA-Website lieferte keine Viertelstundenprodukte.")
  slots: dict[int, float] = {}
  for item in items:
    if not isinstance(item, dict):
      raise ValueError("EXAA-Website lieferte ein unerwartetes Produktformat.")
    slot = _exaa_quarter_slot(item)
    if slot in slots:
      raise ValueError(f"EXAA-Website lieferte Slot {slot} doppelt.")
    try:
      price = float(item.get("Price"))
    except (TypeError, ValueError):
      price = float("nan")
    if not math.isfinite(price):
      price = float("nan")
    slots[slot] = price
  missing = sorted(set(range(96)) - set(slots))
  if missing:
    raise ValueError(f"EXAA-Website lieferte nur {len(slots)} von 96 Slots.")
  return [slots[slot] for slot in range(96)]


def _fetch_exaa_day_ahead_96(
    *,
    target_start_utc: pd.Timestamp,
    target_end_utc: pd.Timestamp,
    idx_96_utc: pd.DatetimeIndex,
    timeout: float = 30.0,
) -> pd.Series:
  """Lädt 96 Viertelstundenpreise für DE von der offiziellen EXAA-Website."""
  delivery_day = target_start_utc.tz_convert("Europe/Berlin").date().isoformat()
  index_response = requests.get(EXAA_TRADING_RESULTS_URL, timeout=timeout)
  index_response.raise_for_status()
  try:
    index_data = index_response.json()
  except ValueError as exc:
    raise ValueError("EXAA-Website lieferte keine gültige JSON-Übersicht.") from exc
  days = index_data.get("days") if isinstance(index_data, dict) else None
  if not isinstance(days, list):
    raise ValueError("EXAA-Website-Übersicht enthält keine Tagesliste.")
  if delivery_day not in days:
    available = ", ".join(str(day) for day in days) or "keine"
    raise ValueError(
        f"EXAA-Website führt Liefertag {delivery_day} derzeit nicht "
        f"(verfügbar: {available})."
    )
  params = {
      "delivery_day": delivery_day,
      "market": EXAA_MARKET,
      "auction": EXAA_AUCTION,
  }
  response = requests.get(EXAA_TRADING_RESULTS_URL, params=params, timeout=timeout)
  response.raise_for_status()
  try:
    payload = response.json()
  except ValueError as exc:
    raise ValueError("EXAA-Website lieferte keine gültige JSON-Antwort.") from exc
  data = payload.get("data") if isinstance(payload, dict) else None
  if not isinstance(data, dict):
    raise ValueError("EXAA-Website-Antwort enthält kein Datenobjekt.")
  values = _parse_exaa_quarter_hour_items(data.get("q"))
  return pd.Series(values, index=idx_96_utc, dtype="float64")


def _get_exaa_fallback_96(
    *,
    label: str,
    market_name: str,
    target_label: str,
    reason: str,
    target_start_utc: pd.Timestamp,
    target_end_utc: pd.Timestamp,
    idx_96_utc: pd.DatetimeIndex,
) -> pd.Series:
  """Holt eine vollständige 96er-Serie von der offiziellen EXAA-Website und loggt sie."""
  delivery_day = target_start_utc.tz_convert("Europe/Berlin").date().isoformat()
  print(
      f"[{label}] ENTSO-E wird für {target_label} nicht genutzt: {reason}. "
      f"Frage offizielle EXAA-Website ab: market={EXAA_MARKET}, "
      f"auction={EXAA_AUCTION}, delivery_day={delivery_day}."
  )
  series = _fetch_exaa_day_ahead_96(
      target_start_utc=target_start_utc,
      target_end_utc=target_end_utc,
      idx_96_utc=idx_96_utc,
  )
  if len(series) != 96 or series.isna().any():
    raise ValueError(
        "EXAA-Website lieferte keine vollständige 96er-Serie für "
        f"{target_label} ({_series_gap_reason(series)})."
    )
  print(
      f"[{label}] EXAA-WEBSITE FALLBACK AKTIV: nutze 96 {market_name}-Werte "
      f"für {target_label} von der offiziellen EXAA-Website "
      f"(market={EXAA_MARKET}, auction={EXAA_AUCTION}) statt von ENTSO-E."
  )
  return series


def _fetch_entsoe_day_ahead_96_with_prev_day_fallback(
    *,
    api_key: str,
    seq: str,
    label: str,
    market_name: str,
    target_label: str,
    prev_label: str,
    target_start_utc: pd.Timestamp,
    target_end_utc: pd.Timestamp,
    prev_start_utc: pd.Timestamp,
    prev_end_utc: pd.Timestamp,
    fallback_series: pd.Series | None = None,
) -> dict[int, float]:
  """Lädt 96 PT15M-Werte für das Ziel-Zeitfenster.

  Fallback-Kette:
    1. ENTSO-E für den Zieltag
    2. Markt-Fallback für den Zieltag, falls die ENTSO-E-Preissequenz fehlt
       oder unvollständig ist: Energy-Charts für SDAC, offizielle
       EXAA-Website für EXAA
    3. ENTSO-E für den Vortag
    4. optional übergebene fallback_series
  """
  idx_96_utc = pd.date_range(
      target_start_utc,
      target_end_utc,
      freq="15min",
      tz="UTC",
      inclusive="left",
  )
  prev_idx_96_utc = pd.date_range(
      prev_start_utc,
      prev_end_utc,
      freq="15min",
      tz="UTC",
      inclusive="left",
  )

  rows: dict[pd.Timestamp, float] = {}
  s_prices = pd.Series(index=idx_96_utc, dtype="float64")
  entsoe_failure_reason: str | None = None

  try:
    raw = EntsoeRawClient(api_key=api_key)
    xml_bytes = raw.query_day_ahead_prices(
        "DE_LU",
        start=target_start_utc - timedelta(days=1),
        end=target_end_utc + timedelta(days=1),
    )
    rows = _extract_pt15m_prices_from_xml(xml_bytes, seq=seq)
    s_prices, target_ok = _slice_complete_96_series(rows, idx_96_utc)
    if target_ok:
      return {step: float(s_prices.iloc[step - 1]) for step in range(1, 97)}

    print(
        f"[{label}] WARNUNG: Unvollständige 96er-Serie für {target_label} "
        f"(Länge={len(s_prices)}, NaNs={int(s_prices.isna().sum())})."
    )
  except Exception as exc:
    entsoe_failure_reason = f"ENTSO-E-Abruf fehlgeschlagen: {exc}"
    rows = {}
    s_prices = pd.Series(index=idx_96_utc, dtype="float64")
    print(f"[{label}] WARNUNG: {entsoe_failure_reason}")

  # 2) Markt-Fallback für den Zieltag (erkannte fehlende Sequenz)
  if market_name == "EXAA":
    market_fallback = _get_exaa_fallback_96
    fallback_name = "EXAA-Website-Fallback"
  else:
    market_fallback = _get_energy_charts_fallback_96
    fallback_name = "Energy-Charts-Fallback"
  market_fallback_error: str | None = None
  try:
    reason = entsoe_failure_reason or (
        f"Preissequenz fehlt oder ist unvollständig ({_series_gap_reason(s_prices)})"
    )
    fallback_series_target = market_fallback(
        label=label,
        market_name=market_name,
        target_label=target_label,
        reason=reason,
        target_start_utc=target_start_utc,
        target_end_utc=target_end_utc,
        idx_96_utc=idx_96_utc,
    )
    return {
        step: float(fallback_series_target.iloc[step - 1]) for step in range(1, 97)
    }
  except Exception as exc:
    market_fallback_error = str(exc)
    print(
        f"[{label}] WARNUNG: {fallback_name} fehlgeschlagen ({exc}) "
        f"-> versuche Vortag {prev_label} über ENTSO-E."
    )

  # 3) Vortag über ENTSO-E
  if entsoe_failure_reason is None:
    try:
      s_prev, prev_ok = _slice_complete_96_series(rows, prev_idx_96_utc)
      if not prev_ok:
        prev_xml_bytes = raw.query_day_ahead_prices(
            "DE_LU",
            start=prev_start_utc - timedelta(days=1),
            end=prev_end_utc + timedelta(days=1),
        )
        prev_rows = _extract_pt15m_prices_from_xml(prev_xml_bytes, seq=seq)
        s_prev, prev_ok = _slice_complete_96_series(prev_rows, prev_idx_96_utc)

      if prev_ok:
        print(
            f"[{label}] FALLBACK AKTIV: nutze 96 {market_name}-Werte vom Vortag "
            f"{prev_label} von ENTSO-E statt {target_label}."
        )
        return {step: float(s_prev.iloc[step - 1]) for step in range(1, 97)}

      print(
          f"[{label}] WARNUNG: Auch Vortag {prev_label} unvollständig "
          f"(Länge={len(s_prev)}, NaNs={int(s_prev.isna().sum())})."
      )
    except Exception as exc:
      print(f"[{label}] WARNUNG: ENTSO-E-Vortag-Abruf fehlgeschlagen ({exc}).")

  # 4) Optional übergebene fallback_series
  if fallback_series is not None and not fallback_series.empty:
    print(
        f"[{label}] WARNUNG: ENTSO-E und Markt-Fallback fehlgeschlagen -> "
        "nutze fallback_series."
    )
    fb = fallback_series.copy()
    fb.index = pd.DatetimeIndex(fb.index).tz_convert("UTC")
    s_prices = (
        fb[~fb.index.duplicated(keep="first")]
        .sort_index()
        .reindex(idx_96_utc)
        .ffill()
        .bfill()
    )
    if s_prices.isna().any() or len(s_prices) != 96:
      raise RuntimeError(
          "Auch fallback_series lieferte keine vollständigen 96 Werte für"
          f" {target_label}."
      )
    return {step: float(s_prices.iloc[step - 1]) for step in range(1, 97)}

  if entsoe_failure_reason is not None:
    raise RuntimeError(
        f"ENTSO-E {label} Abruf für {target_label} fehlgeschlagen: "
        f"{entsoe_failure_reason}. {fallback_name} fehlgeschlagen: "
        f"{market_fallback_error}."
    )
  raise RuntimeError(
      f"Unvollständige 96er-Serie für {target_label} "
      f"(Länge={len(s_prices)}, NaNs={int(s_prices.isna().sum())}) "
      f"und auch für Vortag {prev_label}. "
      f"{fallback_name} fehlgeschlagen: {market_fallback_error}."
  )


def get__price_sdac_d_7__eur_pro_mwh(
    target_start: str | pd.Timestamp,
    fallback_series: pd.Series | None = None,
) -> dict[int, float]:
  print("get__price_sdac_d_7__eur_pro_mwh")
  
  load_dotenv()
  api_key = os.getenv("ENTSOE_API_KEY")
  if not api_key:
    raise RuntimeError("ENTSOE_API_KEY fehlt in der Umgebung / .env.")

  cleaned_start = re.sub(
    r"^(\d{4})_(\d{2})_(\d{2})",
    r"\1-\2-\3",
    str(target_start).strip(),
)
  start_ts = pd.Timestamp(cleaned_start)

  if start_ts.tzinfo is None:
    start_ts = start_ts.tz_localize("Europe/Berlin")

  d7_start_utc = (start_ts - timedelta(days=7)).tz_convert("UTC")
  d7_end_utc = d7_start_utc + timedelta(days=1)
  prev_start_utc = d7_start_utc - timedelta(days=1)
  prev_end_utc = d7_start_utc

  print(
      f"[SDAC D-7] target_start={start_ts} | "
      f"D-7 Tag (UTC)={d7_start_utc.date()} | "
      f"Fenster={d7_start_utc} bis {d7_end_utc} (exklusiv)"
  )

  return _fetch_entsoe_day_ahead_96_with_prev_day_fallback(
      api_key=api_key,
      seq="1",
      label="SDAC D-7",
      market_name="SDAC",
      target_label=str(d7_start_utc.date()),
      prev_label=str(prev_start_utc.date()),
      target_start_utc=d7_start_utc,
      target_end_utc=d7_end_utc,
      prev_start_utc=prev_start_utc,
      prev_end_utc=prev_end_utc,
      fallback_series=fallback_series,
  )


def get__price_sdac_d_2__eur_pro_mwh(
    target_start: str | pd.Timestamp,
    fallback_series: pd.Series | None = None,
) -> dict[int, float]:
  print("get__price_sdac_d_2__eur_pro_mwh")

  load_dotenv()
  api_key = os.getenv("ENTSOE_API_KEY")
  if not api_key:
    raise RuntimeError("ENTSOE_API_KEY fehlt in der Umgebung / .env.")

  cleaned_start = re.sub(
      r"^(\d{4})_(\d{2})_(\d{2})",
      r"\1-\2-\3",
      str(target_start).strip(),
  )
  start_ts = pd.Timestamp(cleaned_start)

  if start_ts.tzinfo is None:
    start_ts = start_ts.tz_localize("Europe/Berlin")

  d2_start_utc = (start_ts - timedelta(days=2)).tz_convert("UTC")
  d2_end_utc = d2_start_utc + timedelta(days=1)
  prev_start_utc = d2_start_utc - timedelta(days=1)
  prev_end_utc = d2_start_utc

  print(
      f"[SDAC D-2] target_start={start_ts} | "
      f"D-2 Tag (UTC)={d2_start_utc.date()} | "
      f"Fenster={d2_start_utc} bis {d2_end_utc} (exklusiv)"
  )

  return _fetch_entsoe_day_ahead_96_with_prev_day_fallback(
      api_key=api_key,
      seq="1",
      label="SDAC D-2",
      market_name="SDAC",
      target_label=str(d2_start_utc.date()),
      prev_label=str(prev_start_utc.date()),
      target_start_utc=d2_start_utc,
      target_end_utc=d2_end_utc,
      prev_start_utc=prev_start_utc,
      prev_end_utc=prev_end_utc,
      fallback_series=fallback_series,
  )


def get__price_sdac_d_1__eur_pro_mwh(
    target_start: str | pd.Timestamp,
    fallback_series: pd.Series | None = None,
) -> dict[int, float]:
  print("get__price_sdac_d_1__eur_pro_mwh")

  load_dotenv()
  api_key = os.getenv("ENTSOE_API_KEY")
  if not api_key:
    raise RuntimeError("ENTSOE_API_KEY fehlt in der Umgebung / .env.")

  cleaned_start = re.sub(
      r"^(\d{4})_(\d{2})_(\d{2})",
      r"\1-\2-\3",
      str(target_start).strip(),
  )
  start_ts = pd.Timestamp(cleaned_start)

  if start_ts.tzinfo is None:
    start_ts = start_ts.tz_localize("Europe/Berlin")

  d1_start_utc = (start_ts - timedelta(days=1)).tz_convert("UTC")
  d1_end_utc = d1_start_utc + timedelta(days=1)
  prev_start_utc = d1_start_utc - timedelta(days=1)
  prev_end_utc = d1_start_utc

  print(
      f"[SDAC D-1] target_start={start_ts} | "
      f"D-1 Tag (UTC)={d1_start_utc.date()} | "
      f"Fenster={d1_start_utc} bis {d1_end_utc} (exklusiv)"
  )

  return _fetch_entsoe_day_ahead_96_with_prev_day_fallback(
      api_key=api_key,
      seq="1",
      label="SDAC D-1",
      market_name="SDAC",
      target_label=str(d1_start_utc.date()),
      prev_label=str(prev_start_utc.date()),
      target_start_utc=d1_start_utc,
      target_end_utc=d1_end_utc,
      prev_start_utc=prev_start_utc,
      prev_end_utc=prev_end_utc,
      fallback_series=fallback_series,
  )


def get__time_since_midnight__minutes() -> dict[int, int]:
  print("get__time_since_midnight__minutes")
  return {step: (step - 1) * 15 for step in range(1, 97)}


def get__sun_is_rising__dummy() -> dict[int, int]:
  print("get__sun_is_rising__dummy")
  result: dict[int, int] = {}
  for step in range(1, 97):
    minute_of_day = (step - 1) * 15
    result[step] = 1 if 360 <= minute_of_day <= 750 else 0
  return result


def get__sun_is_falling__dummy() -> dict[int, int]:
  print("get__sun_is_falling__dummy")
  result: dict[int, int] = {}
  for step in range(1, 97):
    minute_of_day = (step - 1) * 15
    result[step] = 1 if 750 < minute_of_day < 1140 else 0
  return result


def get__sun_is_rising__dummy___X__solar_global__W_pro_qm(
    target_folder_name: str,
    values: dict,
    target_start: str | datetime | None = None,
    slot_code: str | None = None,
    process_root: str | Path = "prod/process_data",
    expected_steps: int = 96,
) -> list[float]:
  """Lädt aswdifd_s.json und aswdir_s.json aus <process_root>/<target_folder_name>/,
    summiert sie pro Timestamp zu solar_global_W_pro_qm und multipliziert das Ergebnis
    mit values['sun_is_rising__dummy'] für alle 96 Zeitschritte."""
  print("get__sun_is_rising__dummy___X__solar_global__W_pro_qm")

  folder_path = Path(process_root) / target_folder_name

  diff_path = folder_path / "aswdifd_s.json"
  dir_path = folder_path / "aswdir_s.json"

  if not diff_path.exists():
    raise FileNotFoundError(f"Verarbeitete JSON-Datei nicht gefunden: {diff_path}")
  if not dir_path.exists():
    raise FileNotFoundError(f"Verarbeitete JSON-Datei nicht gefunden: {dir_path}")

  diff_data = json.loads(diff_path.read_text(encoding="utf-8"))
  dir_data = json.loads(dir_path.read_text(encoding="utf-8"))

  if isinstance(diff_data, dict) and isinstance(dir_data, dict):
    # Falls beide Dicts denselben Timestamp-Schlüsselsatz haben, sauber nach Keys abgleichen
    common_keys = list(diff_data.keys())
    if set(common_keys) != set(dir_data.keys()):
      raise ValueError(
          "Zeitstempel zwischen aswdifd_s.json und aswdir_s.json stimmen nicht"
          " überein."
      )
    diff_raw = [float(diff_data[k]) for k in common_keys]
    dir_raw = [float(dir_data[k]) for k in common_keys]
  elif isinstance(diff_data, list) and isinstance(dir_data, list):
    diff_raw = [float(v) for v in diff_data]
    dir_raw = [float(v) for v in dir_data]
  else:
    raise ValueError(
        "Unerwartetes oder unterschiedliches JSON-Format in"
        f" '{diff_path}' / '{dir_path}'."
    )

  if len(diff_raw) != expected_steps or len(dir_raw) != expected_steps:
    raise ValueError(
        f"Erwartet wurden {expected_steps} Werte pro Strahlungsdatei, "
        f"gefunden wurden {len(diff_raw)} (aswdifd_s) und {len(dir_raw)}"
        " (aswdir_s)."
    )

  solar_global_W_pro_qm = [
      round(max(0.0, d_val) + max(0.0, i_val), 6)
      for d_val, i_val in zip(diff_raw, dir_raw)
  ]

  if "sun_is_rising__dummy" not in values:
    raise KeyError("Schlüssel 'sun_is_rising__dummy' fehlt in 'values'.")

  sun_is_rising_dummy = values["sun_is_rising__dummy"]
  if isinstance(sun_is_rising_dummy, dict):
    sun_dummy_vals = [float(v) for v in sun_is_rising_dummy.values()]
  elif isinstance(sun_is_rising_dummy, (list, tuple)):
    sun_dummy_vals = [float(v) for v in sun_is_rising_dummy]
  else:
    raise ValueError(
        "Unerwarteter Typ für values['sun_is_rising__dummy']: "
        f"{type(sun_is_rising_dummy).__name__}"
    )

  if len(sun_dummy_vals) != expected_steps:
    raise ValueError(
        f"Erwartet wurden {expected_steps} Werte in"
        f" values['sun_is_rising__dummy'], gefunden wurden"
        f" {len(sun_dummy_vals)}."
    )

  return [
      round(dummy * global_val, 6)
      for dummy, global_val in zip(sun_dummy_vals, solar_global_W_pro_qm)
  ]


def get__sun_is_falling__dummy___X__solar_global__W_pro_qm2(
    target_folder_name: str,
    values: dict,
    target_start: str | datetime | None = None,
    slot_code: str | None = None,
    process_root: str | Path = "prod/process_data",
    expected_steps: int = 96,
) -> list[float]:
  """Lädt aswdifd_s.json und aswdir_s.json aus <process_root>/<target_folder_name>/,
    summiert sie pro Timestamp zu solar_global_W_pro_qm und multipliziert das Ergebnis
    mit values['sun_is_falling__dummy'] für alle 96 Zeitschritte."""
  print("get__sun_is_falling__dummy___X__solar_global__W_pro_qm2")

  folder_path = Path(process_root) / target_folder_name

  diff_path = folder_path / "aswdifd_s.json"
  dir_path = folder_path / "aswdir_s.json"

  if not diff_path.exists():
    raise FileNotFoundError(f"Verarbeitete JSON-Datei nicht gefunden: {diff_path}")
  if not dir_path.exists():
    raise FileNotFoundError(f"Verarbeitete JSON-Datei nicht gefunden: {dir_path}")

  diff_data = json.loads(diff_path.read_text(encoding="utf-8"))
  dir_data = json.loads(dir_path.read_text(encoding="utf-8"))

  if isinstance(diff_data, dict) and isinstance(dir_data, dict):
    common_keys = list(diff_data.keys())
    if set(common_keys) != set(dir_data.keys()):
      raise ValueError(
          "Zeitstempel zwischen aswdifd_s.json und aswdir_s.json stimmen nicht"
          " überein."
      )
    diff_raw = [float(diff_data[k]) for k in common_keys]
    dir_raw = [float(dir_data[k]) for k in common_keys]
  elif isinstance(diff_data, list) and isinstance(dir_data, list):
    diff_raw = [float(v) for v in diff_data]
    dir_raw = [float(v) for v in dir_data]
  else:
    raise ValueError(
        "Unerwartetes oder unterschiedliches JSON-Format in"
        f" '{diff_path}' / '{dir_path}'."
    )

  if len(diff_raw) != expected_steps or len(dir_raw) != expected_steps:
    raise ValueError(
        f"Erwartet wurden {expected_steps} Werte pro Strahlungsdatei, "
        f"gefunden wurden {len(diff_raw)} (aswdifd_s) und {len(dir_raw)}"
        " (aswdir_s)."
    )

  solar_global_W_pro_qm = [
      round(max(0.0, d_val) + max(0.0, i_val), 6)
      for d_val, i_val in zip(diff_raw, dir_raw)
  ]

  if "sun_is_falling__dummy" not in values:
    raise KeyError("Schlüssel 'sun_is_falling__dummy' fehlt in 'values'.")

  sun_is_falling_dummy = values["sun_is_falling__dummy"]
  if isinstance(sun_is_falling_dummy, dict):
    sun_dummy_vals = [float(v) for v in sun_is_falling_dummy.values()]
  elif isinstance(sun_is_falling_dummy, (list, tuple)):
    sun_dummy_vals = [float(v) for v in sun_is_falling_dummy]
  else:
    raise ValueError(
        "Unerwarteter Typ für values['sun_is_falling__dummy']: "
        f"{type(sun_is_falling_dummy).__name__}"
    )

  if len(sun_dummy_vals) != expected_steps:
    raise ValueError(
        f"Erwartet wurden {expected_steps} Werte in"
        f" values['sun_is_falling__dummy'], gefunden wurden"
        f" {len(sun_dummy_vals)}."
    )

  return [
      round(dummy * global_val, 6)
      for dummy, global_val in zip(sun_dummy_vals, solar_global_W_pro_qm)
  ]


def get__weekday__dummy(
    target: datetime | date | pd.Timestamp | str,
    weekday: int | str = 0,
) -> dict[int, float]:

  print("get__weekday__dummy")
  weekday_map = {
      "monday": 0,
      "mon": 0,
      "montag": 0,
      "mo": 0,
      "tuesday": 1,
      "tue": 1,
      "dienstag": 1,
      "di": 1,
      "wednesday": 2,
      "wed": 2,
      "mittwoch": 2,
      "mi": 2,
      "thursday": 3,
      "thu": 3,
      "donnerstag": 3,
      "do": 3,
      "friday": 4,
      "fri": 4,
      "freitag": 4,
      "fr": 4,
      "saturday": 5,
      "sat": 5,
      "samstag": 5,
      "sa": 5,
      "sunday": 6,
      "sun": 6,
      "sonntag": 6,
      "so": 6,
  }

  if isinstance(target, str):
    match = re.search(r"\d{4}-\d{2}-\d{2}", target)
    if match and not target.strip()[0].isdigit():
      target = date.fromisoformat(match.group(0))
    else:
      target = datetime.fromisoformat(target)

  if isinstance(weekday, str):
    key = weekday.strip().lower()
    if key not in weekday_map:
      raise ValueError(f"Unbekannter Wochentag: '{weekday}'")
    target_weekday = weekday_map[key]
  else:
    if weekday not in range(7):
      raise ValueError(
          f"weekday muss zwischen 0 (Montag) und 6 (Sonntag) liegen, erhalten:"
          f" {weekday}"
      )
    target_weekday = weekday

  val = (
    1.0
    if pd.to_datetime(
        re.search(r"\d{4}[-_]\d{2}[-_]\d{2}", str(target)).group(0).replace("_", "-")
    ).weekday()
    == target_weekday
    else 0.0
)
  return {step: val for step in range(1, 97)}


def get__ttfexp2_price_eur_mwh2() -> dict[int, float]:
  print("get__ttfexp2_price_eur_mwh2")
  ticker = yf.Ticker("TTF=F")

  # Neuesten Kursstand über Tages-/Intraday-Historie ziehen
  hist = ticker.history(period="5d", interval="1d")
  if hist is not None and not hist.empty and "Close" in hist.columns:
    closes = hist["Close"].dropna()
    if not closes.empty:
      latest_price = float(closes.iloc[-1])
      latest_price_sq = latest_price**2
      latest_dt = pd.Timestamp(closes.index[-1])
      print(
          f"[TTF=F] Letzter Kursstand: {latest_price:.4f} EUR/MWh"
          f" (Stand: {latest_dt}), quadriertes Feature: {latest_price_sq:.6f}"
      )
      return {step: latest_price_sq for step in range(1, 97)}

  # Fallback auf fast_info, falls history leer ist
  fast = getattr(ticker, "fast_info", None)
  last_price = fast.get("lastPrice") if fast else None
  if last_price is not None:
    latest_price = float(last_price)
    latest_price_sq = latest_price**2
    print(
        f"[TTF=F] Letzter Kursstand (fast_info): {latest_price:.4f} EUR/MWh,"
        f" quadriertes Feature: {latest_price_sq:.6f}"
    )
    return {step: latest_price_sq for step in range(1, 97)}

  raise RuntimeError(
      "Konnte keinen aktuellen TTF=F-Preis über yfinance abrufen."
  )


def get__ttf_price_eur_mwh2() -> dict[int, float]:
  print("get__ttf_price_eur_mwh2")
  ticker = yf.Ticker("TTF=F")

  # Neuesten Kursstand über Tages-/Intraday-Historie ziehen
  hist = ticker.history(period="5d", interval="1d")
  if hist is not None and not hist.empty and "Close" in hist.columns:
    closes = hist["Close"].dropna()
    if not closes.empty:
      latest_price = float(closes.iloc[-1])
      latest_dt = pd.Timestamp(closes.index[-1])
      print(
          f"[TTF=F] Letzter Kursstand: {latest_price:.4f} EUR/MWh"
          f" (Stand: {latest_dt})"
      )
      return {step: latest_price for step in range(1, 97)}

  # Fallback auf fast_info, falls history leer ist
  fast = getattr(ticker, "fast_info", None)
  last_price = fast.get("lastPrice") if fast else None
  if last_price is not None:
    latest_price = float(last_price)
    print(f"[TTF=F] Letzter Kursstand (fast_info): {latest_price:.4f} EUR/MWh")
    return {step: latest_price for step in range(1, 97)}

  raise RuntimeError(
      "Konnte keinen aktuellen TTF=F-Preis über yfinance abrufen."
  )


def get__price_exaa_d_W26toNOW__eur_pro_mwh(
    target_start: str | pd.Timestamp,
    fallback_series: pd.Series | None = None,
) -> dict[int, float]:
  print("get__price_exaa_d_W26toNOW_eur_pro_mwh")

  load_dotenv()
  api_key = os.getenv("ENTSOE_API_KEY")
  if not api_key:
    raise RuntimeError("ENTSOE_API_KEY fehlt in der Umgebung / .env.")

  cleaned_start = re.sub(
      r"^(\d{4})_(\d{2})_(\d{2})",
      r"\1-\2-\3",
      str(target_start).strip(),
  )
  start_ts = pd.Timestamp(cleaned_start)

  if start_ts.tzinfo is None:
    start_ts = start_ts.tz_localize("Europe/Berlin")
  else:
    start_ts = start_ts.tz_convert("Europe/Berlin")

  # Genau den Kalendertag von target_start (00:00 Uhr Europe/Berlin bis +1 Tag) nehmen
  day_start_berlin = start_ts.normalize()
  day_end_berlin = day_start_berlin + timedelta(days=1)

  day_start_utc = day_start_berlin.tz_convert("UTC")
  day_end_utc = day_end_berlin.tz_convert("UTC")
  prev_day_start_berlin = day_start_berlin - timedelta(days=1)
  prev_start_utc = prev_day_start_berlin.tz_convert("UTC")
  prev_end_utc = day_start_utc

  print(
      f"[EXAA W26toNOW] target_start={start_ts} | "
      f"Target-Tag={day_start_berlin.date()} | "
      f"Fenster (UTC)={day_start_utc} bis {day_end_utc} (exklusiv)"
  )

  return _fetch_entsoe_day_ahead_96_with_prev_day_fallback(
      api_key=api_key,
      seq="2",
      label="EXAA W26toNOW",
      market_name="EXAA",
      target_label=str(day_start_berlin.date()),
      prev_label=str(prev_day_start_berlin.date()),
      target_start_utc=day_start_utc,
      target_end_utc=day_end_utc,
      prev_start_utc=prev_start_utc,
      prev_end_utc=prev_end_utc,
      fallback_series=fallback_series,
  )


def get__load_forcasted__mw(
    target_folder_name: str | Path,
    target_start: str | pd.Timestamp,
    slot_code: str = "",
    fallback_series: pd.Series | None = None,
) -> dict[int, float]:
  print("get__load_forcasted__mw")

  load_dotenv()
  api_key = os.getenv("ENTSOE_API_KEY")
  if not api_key:
    raise RuntimeError("ENTSOE_API_KEY fehlt in der Umgebung / .env.")

  cleaned_start = re.sub(
      r"^(\d{4})_(\d{2})_(\d{2})",
      r"\1-\2-\3",
      str(target_start).strip(),
  )
  start_ts = pd.Timestamp(cleaned_start)

  if start_ts.tzinfo is None:
    start_ts = start_ts.tz_localize("Europe/Berlin")
  else:
    start_ts = start_ts.tz_convert("Europe/Berlin")

  day_start_berlin = start_ts.normalize()
  day_end_berlin = day_start_berlin + timedelta(days=1)

  day_start_utc = day_start_berlin.tz_convert("UTC")
  day_end_utc = day_end_berlin.tz_convert("UTC")

  print(
      f"[LOAD FORECAST] folder={target_folder_name} | slot={slot_code} | "
      f"Target-Tag={day_start_berlin.date()} | "
      f"Fenster (UTC)={day_start_utc} bis {day_end_utc} (exklusiv)"
  )

  idx_96_utc = pd.date_range(
      day_start_utc,
      day_end_utc,
      freq="15min",
      tz="UTC",
      inclusive="left",
  )

  try:
    raw = EntsoeRawClient(api_key=api_key)
    xml_bytes = raw.query_load_forecast(
        "DE_LU",
        start=day_start_utc - timedelta(days=1),
        end=day_end_utc + timedelta(days=1),
    )
    root = ET.fromstring(xml_bytes)
    ns = {"ns": root.tag.split("}")[0].strip("{")} if "}" in root.tag else {}

    rows_load: dict[pd.Timestamp, float] = {}
    for period in root.findall(".//ns:Period", ns):
      if period.findtext("ns:resolution", namespaces=ns) != "PT15M":
        continue
      t0_raw = period.findtext("ns:timeInterval/ns:start", namespaces=ns)
      if not t0_raw:
        continue
      t0 = pd.Timestamp(t0_raw).tz_convert("UTC")
      for pt in period.findall("ns:Point", ns):
        pos_txt = pt.findtext("ns:position", namespaces=ns)
        val_txt = pt.findtext("ns:quantity", namespaces=ns)
        if val_txt is None:
          val_txt = pt.findtext("ns:price.amount", namespaces=ns)
        if pos_txt is None or val_txt is None:
          continue
        pos = int(pos_txt) - 1
        rows_load[t0 + pos * timedelta(minutes=15)] = float(val_txt)

    if not rows_load:
      raise ValueError(
          "Keine PT15M-Load-Forecast-Werte von ENTSO-E für"
          f" {day_start_berlin.date()} erhalten."
      )

    s_load = pd.Series(rows_load, dtype="float64").sort_index()
    s_load = (
        s_load[~s_load.index.duplicated(keep="first")]
        .reindex(idx_96_utc)
        .ffill()
        .bfill()
    )

    if s_load.isna().any() or len(s_load) != 96:
      raise ValueError(
          f"Unvollständige 96er-Lastserie für {day_start_berlin.date()} (Länge="
          f"{len(s_load)}, NaNs={int(s_load.isna().sum())})."
      )

  except Exception as exc:
    if fallback_series is not None and not fallback_series.empty:
      print(
          f"[LOAD FORECAST] WARNUNG: ENTSO-E fehlgeschlagen ({exc}) -> nutze"
          " fallback_series."
      )
      fb = fallback_series.copy()
      fb.index = pd.DatetimeIndex(fb.index).tz_convert("UTC")
      s_load = (
          fb[~fb.index.duplicated(keep="first")]
          .sort_index()
          .reindex(idx_96_utc)
          .ffill()
          .bfill()
      )
      if s_load.isna().any() or len(s_load) != 96:
        raise RuntimeError(
            "Auch fallback_series lieferte keine vollständigen 96 Werte für"
            f" {day_start_berlin.date()}."
        ) from exc
    else:
      raise RuntimeError(
          f"ENTSO-E Load-Forecast-Abruf für {day_start_berlin.date()}"
          f" fehlgeschlagen: {exc}"
      ) from exc

  return {step: float(s_load.iloc[step - 1]) for step in range(1, 97)}

################
### DWD download and processing
################

def cut_and_aggregate_grib_data(
    saved_files_paths: dict[str, list[Path]],
    target_folder_name: str,
    process_root: str | Path = "prod/process_data",
    lat_bounds: tuple[float, float] = (47.2, 55.1),
    lon_bounds: tuple[float, float] = (5.8, 15.1),
    num_15min_steps: int = 96,
) -> dict[str, pd.Series]:
  """Aggregiert die Gitterpunkte innerhalb der Box und schreibt 15-Minuten-Reihen.

  Für ICON-EU-Nativgitter werden die Zellzentren aus CLAT/CLON verwendet;
  reguläre Lat/Lon-Felder bleiben ebenfalls unterstützt.
  """
  print("cut_and_aggregate_grib_data")

  lat_min, lat_max = sorted(lat_bounds)
  lon_min, lon_max = sorted(lon_bounds)

  out_dir = Path(process_root) / target_folder_name
  out_dir.mkdir(parents=True, exist_ok=True)

  processed_dict: dict[str, pd.Series] = {}
  coordinate_paths = {
      name: saved_files_paths.get(name, [])
      for name in ("clat", "clon")
  }
  grid_lat: np.ndarray | None = None
  grid_lon: np.ndarray | None = None

  if any(coordinate_paths.values()):
    if any(len(paths) != 1 for paths in coordinate_paths.values()):
      raise ValueError(
          "Für das ICON-EU-Nativgitter wird genau eine CLAT- und eine "
          "CLON-Datei benötigt."
      )

    grid_coordinates: dict[str, np.ndarray] = {}
    for name, paths in coordinate_paths.items():
      coordinate_path = Path(paths[0])
      if not coordinate_path.is_file():
        raise FileNotFoundError(
            f"ICON-EU-Koordinatendatei nicht gefunden: {coordinate_path}"
        )
      coordinate_ds = xr.open_dataset(
          coordinate_path,
          engine="cfgrib",
          backend_kwargs={"indexpath": ""},
      )
      try:
        coordinate_var = next(iter(coordinate_ds.data_vars))
        grid_coordinates[name] = np.asarray(
            coordinate_ds[coordinate_var].values,
            dtype=float,
        ).reshape(-1)
      finally:
        coordinate_ds.close()

    grid_lat = grid_coordinates["clat"]
    grid_lon = grid_coordinates["clon"]
    if grid_lat.size != grid_lon.size:
      raise ValueError(
          f"ICON-EU CLAT/CLON haben unterschiedliche Punktzahlen: "
          f"{grid_lat.size} und {grid_lon.size}."
      )
    grid_mask = (
        np.isfinite(grid_lat)
        & np.isfinite(grid_lon)
        & (grid_lat >= lat_min)
        & (grid_lat <= lat_max)
        & (grid_lon >= lon_min)
        & (grid_lon <= lon_max)
    )
    grid_indices = np.flatnonzero(grid_mask)
    if grid_indices.size == 0:
      raise ValueError(
          "Keine ICON-EU-Gitterpunkte innerhalb der angegebenen "
          f"Lat/Lon-Box gefunden: {lat_bounds}, {lon_bounds}."
      )

  for var_name, file_paths in saved_files_paths.items():
    if var_name in {"clat", "clon"}:
      continue

    native_records: list[tuple[pd.Timestamp, float]] = []

    for path in file_paths:
      p = Path(path)
      if not p.exists():
        continue

      ds = xr.open_dataset(p, engine="cfgrib", backend_kwargs={"indexpath": ""})
      try:
        data_var = next(iter(ds.data_vars))
        da = ds[data_var]

        lat_name = next(
            (name for name in ("latitude", "lat") if name in da.coords),
            None,
        )
        lon_name = next(
            (name for name in ("longitude", "lon") if name in da.coords),
            None,
        )

        if lat_name is not None and lon_name is not None:
          lat_vals = da[lat_name].values
          lon_vals = da[lon_name].values

          lat_slice = (
              slice(lat_min, lat_max)
              if lat_vals[0] <= lat_vals[-1]
              else slice(lat_max, lat_min)
          )
          lon_slice = (
              slice(lon_min, lon_max)
              if lon_vals[0] <= lon_vals[-1]
              else slice(lon_max, lon_min)
          )
          box_da = da.sel({lat_name: lat_slice, lon_name: lon_slice})
        elif grid_lat is not None and grid_lon is not None:
          point_dims = [
              dim for dim, size in da.sizes.items() if size == grid_lat.size
          ]
          if len(point_dims) != 1:
            raise ValueError(
                f"Für {p} wurde keine eindeutige Gitterpunkt-Dimension mit "
                f"{grid_lat.size} Zellen gefunden (Dimensionen: {dict(da.sizes)})."
            )
          box_da = da.isel({point_dims[0]: grid_indices})
        else:
          raise ValueError(
              f"{p} enthält keine Lat/Lon-Koordinaten und es wurden keine "
              "CLAT/CLON-Dateien für das ICON-EU-Nativgitter übergeben."
          )

        box_mean = float(box_da.mean(skipna=True).values)

        if var_name in ("aswdir_s", "aswdifd_s"):
          box_mean = max(0.0, box_mean)

        valid_time = (
            pd.Timestamp(da["valid_time"].values)
            if "valid_time" in da.coords
            else pd.Timestamp(da["time"].values)
        )
        if valid_time.tzinfo is None:
          valid_time = valid_time.tz_localize("UTC")
        else:
          valid_time = valid_time.tz_convert("UTC")

        native_records.append((valid_time, box_mean))
      finally:
        ds.close()

    if native_records:
      native_records.sort(key=lambda item: item[0])
      native_series = pd.Series(
          data=[val for _, val in native_records],
          index=pd.DatetimeIndex([ts for ts, _ in native_records]),
          name=var_name,
      )
      native_series = native_series[
          ~native_series.index.duplicated(keep="first")
      ].sort_index()

      start_15m = native_series.index.min()
      grid_15m = pd.date_range(
          start=start_15m, periods=num_15min_steps, freq="15min"
      )
      union_index = native_series.index.union(grid_15m).sort_values()
      filled_series = (
          native_series.reindex(union_index)
          .ffill()
          .reindex(grid_15m)
          .tz_convert("Europe/Berlin")
      )
      filled_series.name = var_name
    else:
      filled_series = pd.Series(
          dtype=float,
          index=pd.DatetimeIndex([], tz="Europe/Berlin"),
          name=var_name,
      )

    processed_dict[var_name] = filled_series

    var_file = out_dir / f"{var_name}.json"
    serializable = {
        ts.isoformat(): (None if pd.isna(val) else float(val))
        for ts, val in filled_series.items()
    }
    var_file.write_text(json.dumps(serializable, indent=2), encoding="utf-8")

  return processed_dict


def get_dwd_forcast(
    target_start: str | datetime,
    slot_code: str,
    out_root: str | Path = "prod/raw_data",
    process_root: str | Path = "prod/process_data",
) -> dict[str, pd.Series]:
  print("get_dwd_forcast")

  slot_key = str(slot_code).strip().upper()

  # Pro Slot ("S1".."S8") (download_from_time, download_until_time) eintragen
  slot_windows: dict[str, tuple[int, int]] = {
      "S1": (71, 96),
      "S2": (47, 71),
      "S3": (23, 46),
      "S4": (23, 46),
      "S5": (23, 46),
      "S6": (23, 46),
      "S7": (23, 46),
      "S8": (23, 46),
  }

  if slot_key not in slot_windows:
    raise ValueError(
        f"Unbekannter slot_code '{slot_code}'. Erwartet wird einer von"
        f" {sorted(slot_windows)}."
    )

  download_from_time, download_until_time = slot_windows[slot_key]

  raw_start = (
      target_start.isoformat()
      if isinstance(target_start, datetime)
      else str(target_start)
  )
  safe_start = re.sub(r'[<>:"/\\|?*\x00-\x1f]', "_", raw_start).strip(" .")
  safe_slot = re.sub(r'[<>:"/\\|?*\x00-\x1f]', "_", slot_key).strip(" .")
  target_folder_name = f"{safe_start}_{safe_slot}".strip(" .")

  # download gribs
  saved_files_paths = download_icon_eu_00_raw(
      target_name=target_folder_name,
      min_step=download_from_time,
      max_step=download_until_time,
      out_root=out_root,
  )

  # cut box, aggregate grib data, write in dict
  forecast_dict = cut_and_aggregate_grib_data(
      saved_files_paths=saved_files_paths,
      target_folder_name=target_folder_name,
      process_root=process_root,
  )
  # delete raw data for this target + slot before returning
  raw_root = Path(out_root).resolve()
  raw_target_dir = (raw_root / target_folder_name).resolve()
  if raw_target_dir.exists() and raw_target_dir != raw_root and raw_root in raw_target_dir.parents:
    shutil.rmtree(raw_target_dir)


  return target_folder_name


def _extract_step_timestamp(filename: str) -> str:
  """Extrahiert den 3-stelligen Forecast-Step (z. B. '017') aus dem GRIB-Dateinamen."""
  m = re.search(r"PT(\d{3})H\d{2}M\.grib2(?:\.bz2)?$", filename)
  if m:
    return m.group(1)

  m = re.search(r"_(\d{3})_[A-Z0-9_]+\.grib2(?:\.bz2)?$", filename)
  if m:
    return m.group(1)
  m_fallback = re.search(
      r"(?<!\d)(\d{3})(?!\d)",
      filename.removesuffix(".bz2").removesuffix(".grib2"),
  )
  if m_fallback:
    return m_fallback.group(1)
  raise ValueError(
      f"Konnte keinen 3-stelligen Step-Timestamp aus '{filename}' extrahieren."
  )


def download_icon_eu_00_raw(
    target_name: str,
    min_step: int = 24,
    max_step: int = 96,
    out_root: str | Path = "prod/raw_data",
) -> dict[str, list[Path]]:
  """Lädt Forecast-Steps und CLAT/CLON des heutigen ICON-EU-00-UTC-Laufs."""
  print("download_icon_eu_00_raw")

  base_url = "https://opendata.dwd.de/weather/nwp/v1/m/icon-eu/p/"
  run_name = f"{datetime.now().date().isoformat()}T00:00"
  encoded_run_name = quote(run_name, safe="")
  variables = {
      "u_10m": "U_10M",
      "v_10m": "V_10M",
      "t_2m": "T_2M",
      "aswdir_s": "ASWDIR_S",
      "aswdifd_s": "ASWDIFD_S",
      "clat": "CLAT",
      "clon": "CLON",
  }
  saved_files: dict[str, list[Path]] = {}

  for var_name, dwd_var_name in variables.items():
    field_min_step = 0 if var_name in {"clat", "clon"} else min_step
    field_max_step = 0 if var_name in {"clat", "clon"} else max_step
    var_url = urljoin(
        base_url,
        f"{dwd_var_name}/r/{encoded_run_name}/s/",
    )
    resp = requests.get(var_url, timeout=30)
    resp.raise_for_status()

    remote_names = sorted(
        set(re.findall(r'href="([^"]+\.grib2(?:\.bz2)?)"', resp.text))
    )

    parsed_items: list[tuple[str, str]] = []
    for raw_name in remote_names:
      step_ts = _extract_step_timestamp(Path(raw_name).name)
      if field_min_step <= int(step_ts) <= field_max_step:
        parsed_items.append((step_ts, raw_name))

    total_steps = len(parsed_items)
    print(
        f"[ICON-EU 00] Starte Download für '{var_name}' ({total_steps} Dateien)..."
    )

    var_dir = Path(out_root) / target_name / var_name
    var_dir.mkdir(parents=True, exist_ok=True)
    var_saved: list[Path] = []

    for idx, (step_ts, raw_name) in enumerate(parsed_items, start=1):
      clean_name = Path(raw_name).name

      ts_dir = var_dir / step_ts
      ts_dir.mkdir(parents=True, exist_ok=True)

      is_bz2 = clean_name.endswith(".bz2")
      grib_filename = clean_name[:-4] if is_bz2 else clean_name
      target_filename = f"{target_name}_{var_name}_{step_ts}_{grib_filename}"
      out_path = ts_dir / target_filename

      if not out_path.exists():
        print(f"  [{var_name}] Lade Step {step_ts} ({idx}/{total_steps})...")
        file_url = urljoin(var_url, raw_name)
        r = requests.get(file_url, timeout=60)
        r.raise_for_status()
        content = bz2.decompress(r.content) if is_bz2 else r.content
        out_path.write_bytes(content)

      var_saved.append(out_path)

    print(
        f"[ICON-EU 00 | {field_min_step:03d}..{field_max_step:03d}] "
        f"{var_name} fertig: "
        f"{len(var_saved)}/{total_steps} Dateien in '{var_dir}'"
    )
    saved_files[var_name] = var_saved

  return saved_files

############
# get__t2m_gradCelsius
############
def get__t2m_gradCelsius(
    target_folder_name: str,
    target: object = None,
    slot_code: str | None = None,
    process_root: str | Path = "prod/process_data",
    expected_steps: int = 96,
) -> list[float]:
  """Lädt die 96 Temperaturwerte aus <process_root>/<target_folder_name>/t_2m.json
    und gibt sie in °C als 96-elementige Liste zurück."""
  print("get__t2m_gradCelsius")

  json_path = Path(process_root) / target_folder_name / "t_2m.json"
  if not json_path.exists():
    raise FileNotFoundError(f"Verarbeitete JSON-Datei nicht gefunden: {json_path}")

  data = json.loads(json_path.read_text(encoding="utf-8"))

  if isinstance(data, dict):
    raw_values = list(data.values())
  elif isinstance(data, list):
    raw_values = data
  else:
    raise ValueError(
        f"Unerwartetes JSON-Format in '{json_path}': {type(data).__name__}"
    )

  if len(raw_values) != expected_steps:
    raise ValueError(
        f"Erwartet wurden {expected_steps} Werte in '{json_path}', "
        f"gefunden wurden {len(raw_values)}."
    )

  return [
      round(float(val) - 273.15, 6) if float(val) > 150.0 else round(float(val), 6)
      for val in raw_values
  ]

############
# get__wind_ges__m_pro_s
############

def _load_96_values_from_json(
    json_path: Path,
    expected_steps: int = 96,
) -> list[float]:
  """Lädt genau 96 numerische Werte aus der gespeicherten JSON-Datei."""
  if not json_path.exists():
    raise FileNotFoundError(f"Verarbeitete JSON-Datei nicht gefunden: {json_path}")

  data = json.loads(json_path.read_text(encoding="utf-8"))

  if isinstance(data, dict):
    raw_values = list(data.values())
  elif isinstance(data, list):
    raw_values = data
  else:
    raise ValueError(
        f"Unerwartetes JSON-Format in '{json_path}': {type(data).__name__}"
    )

  if len(raw_values) != expected_steps:
    raise ValueError(
        f"Erwartet wurden {expected_steps} Werte in '{json_path}', "
        f"gefunden wurden {len(raw_values)}."
    )

  return [float(v) for v in raw_values]


def get__wind_ges__m_pro_s(
    target_folder_name: str,
    target_start: str | datetime | None = None,
    slot_code: str | None = None,
    process_root: str | Path = "prod/process_data",
    expected_steps: int = 96,
) -> list[float]:
  """Lädt die 96 Werte für u_10m und v_10m aus <process_root>/<target_folder_name>/
    und berechnet für jeden Zeitschritt sqrt(u_10m^2 + v_10m^2) in m/s."""
  print("get__wind_ges__m_pro_s")

  folder_path = Path(process_root) / target_folder_name

  u_values = _load_96_values_from_json(
      json_path=folder_path / "u_10m.json",
      expected_steps=expected_steps,
  )
  v_values = _load_96_values_from_json(
      json_path=folder_path / "v_10m.json",
      expected_steps=expected_steps,
  )

  return [
      round(math.sqrt(u * u + v * v), 6)
      for u, v in zip(u_values, v_values)
  ]

############
# compute_and_save_payload
############

def _extract_step_value(raw_value: object, step: int) -> float:
  """Liest den Wert für Zeitschritt `step` (1..96) aus Dict, Liste oder Skalar."""
  if isinstance(raw_value, dict):
    if step in raw_value:
      return float(raw_value[step])
    str_step = str(step)
    if str_step in raw_value:
      return float(raw_value[str_step])
    raise KeyError(
        f"Zeitschritt {step} fehlt im Feature-Dictionary (verfügbare Keys:"
        f" {list(raw_value.keys())[:5]}...)."
    )
  if isinstance(raw_value, (list, tuple)):
    if len(raw_value) != 96:
      raise ValueError(
          f"Erwartet wurden 96 Elemente in Feature-Liste, erhalten:"
          f" {len(raw_value)}."
      )
    return float(raw_value[step - 1])
  if isinstance(raw_value, (int, float)):
    return float(raw_value)
  raise TypeError(
      f"Nicht unterstützter Feature-Typ für Schritt {step}:"
      f" {type(raw_value).__name__}"
  )


def compute_and_save_payload(
    payload: dict,
    coeffs: dict[str, float],
    values: dict,
    save_path: str | Path,
    expected_steps: int = 96,
) -> dict:
  """Berechnet für alle 96 Zeitschritte (1..96) die lineare Modellprognose,
    schreibt sie als Liste in payload['values'] und speichert die Payload als JSON."""
  print("compute_and_save_payload")

  forecast_values: list[float] = []

  for step in range(1, expected_steps + 1):
    step_forecast = 0.0
    for feature_name, coeff in coeffs.items():
      if feature_name not in values:
        raise KeyError(
            f"Benötigtes Feature '{feature_name}' fehlt in 'values'."
        )
      feature_val = _extract_step_value(values[feature_name], step)
      step_forecast += float(coeff) * feature_val
    forecast_values.append(round(step_forecast, 6))

  payload["values"] = forecast_values

  target_file = Path(save_path)
  target_file.parent.mkdir(parents=True, exist_ok=True)
  target_file.write_text(
      json.dumps(payload, indent=2),
      encoding="utf-8",
  )
  print(f"Gespeichert nach: {target_file}")

  return payload

if __name__ == "__main__":
  main()