import cfgrib
import pandas as pd
import xarray as xr

grib_path = "data/era5/BT__W2526__era5_t2m_W2526_BigBoxDE.grib"  # ggf. anpassen
ds = xr.merge(cfgrib.open_datasets(grib_path), compat="override")
t2m_var = "t2m" if "t2m" in ds else "2m_temperature"

s = ds[t2m_var].mean(dim=[d for d in ("latitude", "longitude") if d in ds.dims]).to_series()
s.index = pd.to_datetime(s.index, utc=True)
s = s.sort_index()

print("Anzahl Werte:", len(s))
print("Min / Max Zeit:", s.index.min(), "->", s.index.max())
print("Fehlende Stundenschritte (> 1h):", s.index.to_series().diff().gt(pd.Timedelta("1h")).sum())
print("NaNs in Rohdaten:", s.isna().sum())
print("Top 10 häufigste Einzelwerte:\n", s.value_counts().head(10))