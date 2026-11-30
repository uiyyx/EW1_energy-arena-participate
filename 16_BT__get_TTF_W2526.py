from pathlib import Path
import numpy as np
import pandas as pd
import yfinance as yf

# Winterzeitraum W2526 (inkl. Puffer-Tag am Ende, damit der letzte Tag komplett gefüllt wird)
start_date = "2025-10-27"
end_date = "2026-03-28"  # exklusives Enddatum bei yfinance -> lädt bis 2026-03-27
target_end_ts = pd.Timestamp("2026-03-27 23:45:00", tz="UTC")

out_csv = Path("data/gas/ttf_W2526_daily_to_15min_utc.csv")

# 1. Tägliche TTF-Gaspreisdaten (Ticker TTF=F) abrufen
ticker = yf.Ticker("TTF=F")
df_daily = ticker.history(start=start_date, end=end_date, interval="1d", auto_adjust=False)

if df_daily.empty:
    raise RuntimeError("Keine TTF-Daten von yfinance erhalten. Bitte Zeitraum oder Netzwerk prüfen.")

# Index auf UTC-Tagesbeginn (00:00:00+00:00) normieren
idx_utc = pd.to_datetime(df_daily.index, utc=True).normalize()
s_daily = pd.Series(df_daily["Close"].to_numpy(dtype=float), index=idx_utc, name="ttf_price_eur_mwh")
s_daily = s_daily[~s_daily.index.duplicated(keep="last")].sort_index()

# 2. Auf 15-Minuten-Raster (UTC) erweitern und per Forward-Fill auf die Viertelstunden verteilen
start_ts = s_daily.index.min()
grid_15m = pd.date_range(start=start_ts, end=target_end_ts, freq="15min", tz="UTC")

df_15m = (
    s_daily.reindex(grid_15m)
    .ffill()
    .to_frame()
    .rename_axis("timestamp")
    .reset_index()
)

# Optional: Wochenend-/Feiertagslücken von TTF=F wurden durch .ffill() vom letzten Handelstag fortgeführt;
# falls noch führende NaNs am allerersten Tag existieren, diese gezielt mit bfill auffüllen:
df_15m["ttf_price_eur_mwh"] = df_15m["ttf_price_eur_mwh"].bfill()

out_csv.parent.mkdir(parents=True, exist_ok=True)
df_15m.to_csv(out_csv, index=False)

print("Gespeichert:", out_csv)
print("Zeilen:", len(df_15m), "| Zeitraum:", df_15m["timestamp"].min(), "bis", df_15m["timestamp"].max())
print("NaNs:", df_15m["ttf_price_eur_mwh"].isna().sum())
print(df_15m.head(10))