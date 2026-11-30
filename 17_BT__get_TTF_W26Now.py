from pathlib import Path
import pandas as pd
import yfinance as yf

# Aktueller Winterzeitraum W26NOW (Ende Oktober 2026 bis heute, inkl. +1 Tag exklusives Enddatum bei yfinance)
start_date = "2026-10-26"
end_date = "2026-11-29"  # exklusives Enddatum bei yfinance -> erfasst Daten bis einschl. 2026-11-28
target_end_ts = pd.Timestamp("2026-11-28 23:45:00", tz="UTC")

out_csv = Path("data/gas/ttf_W26NOW_15min_utc.csv")

# 1. Tägliche TTF-Gaspreisdaten (Close in EUR/MWh) abrufen
ticker = yf.Ticker("TTF=F")
df_daily = ticker.history(start=start_date, end=end_date, interval="1d", auto_adjust=False)

if df_daily.empty:
    raise RuntimeError("Keine TTF-Daten von yfinance erhalten. Bitte Zeitraum, Ticker oder Netzwerk prüfen.")

# Index auf UTC-Tagesbeginn (00:00:00+00:00) normieren und Duplikate bereinigen
idx_utc = pd.to_datetime(df_daily.index, utc=True).normalize()
s_daily = pd.Series(df_daily["Close"].to_numpy(dtype=float), index=idx_utc, name="ttf_price_eur_mwh")
s_daily = s_daily[~s_daily.index.duplicated(keep="last")].sort_index()

# 2. Auf 15-Minuten-Raster (UTC) erweitern und per Forward-Fill auf jede Viertelstunde verteilen
start_ts = pd.Timestamp(f"{start_date} 00:00:00", tz="UTC")
grid_15m = pd.date_range(start=start_ts, end=target_end_ts, freq="15min", tz="UTC")

# Vorhandene Tageswerte im 15min-Raster platzieren und per ffill auf alle 96 Viertelstunden/Tag fortführen
df_15m = (
    s_daily.reindex(grid_15m)
    .ffill()
    .bfill()  # falls der allererste Tag vor dem ersten Handelstag liegt
    .to_frame()
    .rename_axis("timestamp")
    .reset_index()
)

out_csv.parent.mkdir(parents=True, exist_ok=True)
df_15m.to_csv(out_csv, index=False)

print("Gespeichert:", out_csv)
print("Zeilen:", len(df_15m), "| Zeitraum:", df_15m["timestamp"].min(), "bis", df_15m["timestamp"].max())
print("NaNs:", df_15m["ttf_price_eur_mwh"].isna().sum())
print(df_15m.head(10))
print(df_15m.tail(10))