import os
from pathlib import Path
from dotenv import load_dotenv
from entsoe import EntsoePandasClient
import pandas as pd

# .env laden (falls vorhanden) und ENTSO-E Key aus Umgebungsvariable lesen
load_dotenv()
api_key = os.getenv("ENTSOE_API_KEY") or os.getenv("ENTSO_E_API_KEY")
if not api_key:
    raise RuntimeError(
        "Kein ENTSO-E API-Key gefunden. Bitte ENTSOE_API_KEY in .env oder als Umgebungsvariable setzen."
    )

# Zeitraum anpassen (Start inklusiv, Ende exklusiv; in UTC)
start = pd.Timestamp("2025-10-27 00:00:00", tz="UTC")
end = pd.Timestamp("2026-03-28 00:00:00", tz="UTC")
out_csv = Path("data/era5/BT__W2526_entsoe_day_ahead_load_forecast_de_lu_15min_utc.csv")
col_name = "load_forecast_mw"

client = EntsoePandasClient(api_key=api_key)

# Day-ahead Total Load Forecast für DE_LU abrufen
raw = client.query_load_forecast("DE_LU", start=start, end=end)

# Falls query_load_forecast ein DataFrame statt einer Series zurückgibt, relevante Spalte extrahieren
if isinstance(raw, pd.DataFrame):
    if "Forecasted Load" in raw.columns:
        s = raw["Forecasted Load"]
    elif "Actual Load" in raw.columns:
        s = raw["Actual Load"]
    else:
        s = raw.iloc[:, 0]
else:
    s = raw

s = pd.to_numeric(s, errors="coerce").dropna()

# Index nach UTC konvertieren und doppelte Zeitstempel (z. B. bei Zeitumstellung) mitteln
idx_utc = pd.DatetimeIndex(s.index)
if idx_utc.tz is None:
    idx_utc = idx_utc.tz_localize("UTC")
else:
    idx_utc = idx_utc.tz_convert("UTC")

s_utc = pd.Series(s.to_numpy(), index=idx_utc, name=col_name)
s_utc = s_utc.groupby(level=0).mean().sort_index()

# Auf durchgehendes 15-Minuten-Raster (UTC) ausrichten
grid_15m = pd.date_range(start=start, end=end - pd.Timedelta(minutes=15), freq="15min", tz="UTC")
s_15m = s_utc.reindex(grid_15m)

# Falls die Rohdaten im abgerufenen Zeitraum stündlich vorliegen, auf 15-Minuten-Slots abbilden
if s_15m.isna().mean() > 0.5 and s_utc.notna().any():
    combined = s_utc.reindex(s_utc.index.union(grid_15m)).sort_index().ffill()
    s_15m = combined.reindex(grid_15m)

df_out = s_15m.rename_axis("timestamp").reset_index()
df_out["timestamp"] = df_out["timestamp"].dt.strftime("%Y-%m-%d %H:%M:%S+00:00")

out_csv.parent.mkdir(parents=True, exist_ok=True)
df_out.to_csv(out_csv, index=False)

print("Gespeichert:", out_csv)
print("Spalten:", list(df_out.columns))
print("Zeilen:", len(df_out), "| Zeitraum:", df_out["timestamp"].min(), "bis", df_out["timestamp"].max())
print(f"Fehlende Werte (NaN) in {col_name}:", int(df_out[col_name].isna().sum()))
print(df_out.head(10))