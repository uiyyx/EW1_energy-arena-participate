# Context Handover

Last updated: 2026-12-30

## Current state

Price loading in `02_compute_payload.py` now has fallbacks when ENTSO-E does not
return a complete 96-value 15-minute price series for the target day.

Fallback chain:

1. ENTSO-E target day
2. Market fallback for the target day
   - SDAC -> Energy-Charts API
   - EXAA -> official EXAA website
3. ENTSO-E previous day
4. Optional `fallback_series` argument

"Missing" means the ENTSO-E response is empty, truncated, or contains NaN values
for the target window. An ENTSO-E request exception also triggers the market
fallback.

## Fallback sources

### SDAC: Energy-Charts API

- Endpoint: `https://api.energy-charts.info/price`
- Bidding zone: `bzn=DE-LU` (SDAC only).
- Response arrays: `unix_seconds` and `price` in EUR/MWh.
- Energy-Charts does not provide EXAA prices, so EXAA never uses this source.

### EXAA: official EXAA website

- Page: `https://www.exaa.at/marktdaten/aktuelle-handelsergebnisse/`
- Data endpoint: `https://www.exaa.at/data/trading-results`
- Base GET returns `{"days": [...], "regions": ["AT", "BE", "DE", "FR", "NL"]}`.
- Query: `?delivery_day=YYYY-MM-DD&market=DE&auction=grey`
- `auction=grey` is `EXAA Spot Grey Power`.
- Response contains `data.q` with 96 quarter-hour products (`Q01_1` ... `Q24_4`)
  and prices in `Price`.
- Parser uses `Product` code, falls back to the time range in `ProductText`,
  maps slots 0..95, rejects missing or duplicate slots.

## Logging

The code prints clear messages on stdout:

- `ENTSO-E wird für ... nicht genutzt: Preissequenz fehlt oder ist unvollständig (...). Frage offizielle EXAA-Website ab: market=DE, auction=grey, delivery_day=...`
- `EXAA-WEBSITE FALLBACK AKTIV: nutze 96 EXAA-Werte ... von der offiziellen EXAA-Website (market=DE, auction=grey) statt von ENTSO-E.`
- `ENERGY-CHARTS FALLBACK AKTIV: nutze 96 SDAC-Werte ... von der Energy-Charts API (Fraunhofer ISE, bzn=DE-LU) statt von ENTSO-E.`
- `WARNUNG: ...-Fallback fehlgeschlagen (...) -> versuche Vortag ... über ENTSO-E.`

## Known limitations

- The EXAA website only lists a few recent delivery days (for example, on
  2026-12-30 it listed 2026-12-31, 2026-12-30 and 2026-12-29). Older delivery
  days fail the EXAA fallback with a clear error and the code continues with the
  previous-day ENTSO-E fallback. This is acceptable.
- Older EXAA history is not on the website; Wiener Boerse sFTP would be needed
  for that.
- Energy-Charts returned HTTP 503 from this environment for all tested dates, so
  live Energy-Charts fallback was not verified. Its tests use mocks.
- The EXAA fallback was verified live for delivery day 2026-12-31: 96 values,
  0 NaN, first 113.0, last 25.01 EUR/MWh.

## Tests

Offline tests:

```bash
python -m unittest tests.test_energy_charts_fallback tests.test_exaa_website_fallback tests.test_sdac_exaa_prev_day_fallback
```

Last result: 37 tests OK.

Files:

- `tests/test_energy_charts_fallback.py`: SDAC Energy-Charts fallback and parser.
- `tests/test_exaa_website_fallback.py`: EXAA website fallback and parser.
- `tests/test_sdac_exaa_prev_day_fallback.py`: previous-day ENTSO-E path, with
  both market fallbacks patched to fail so tests stay offline.

Full suite before this change had one unrelated pre-existing failure:
`test_starter_dst.StarterDstTests.test_smard_csv_preserves_both_autumn_hour_occurrences`.

## Git state

Changes are uncommitted:

- `02_compute_payload.py`
- `tests/test_sdac_exaa_prev_day_fallback.py`
- `tests/test_energy_charts_fallback.py` (new)
- `tests/test_exaa_website_fallback.py` (new)
- README and this handover document
