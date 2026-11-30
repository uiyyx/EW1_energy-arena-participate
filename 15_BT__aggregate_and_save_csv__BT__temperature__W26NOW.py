from pathlib import Path
import cfgrib
import numpy as np
import pandas as pd
import xarray as xr

grib_path = Path("data/era5/BT__W2526__era5_t2m_W26NOW_BigBoxDE.grib")
out_csv = Path("data/era5/BT__W2526__era5_t2m_W26NOW_BigBoxDE_15min.csv")


def to_series_df(da_1d: xr.DataArray, col_name: str) -> pd.DataFrame:
    """Wandelt ein räumlich bereits gemitteltes DataArray in ein (timestamp, col_name)-DataFrame um."""
    vals = np.asarray(da_1d.values, dtype=float).ravel()

    if "step" in da_1d.dims and da_1d.sizes["step"] > 1:
        if (
            "valid_time" in da_1d.coords
            and np.asarray(da_1d["valid_time"].values).size == vals.size
        ):
            vt_raw = da_1d["valid_time"].values
        else:
            base_t = pd.to_datetime(da_1d["time"].values).to_numpy(dtype="datetime64[ns]")
            steps = pd.to_timedelta(da_1d["step"].values).to_numpy(dtype="timedelta64[ns]")
            vt_raw = (base_t[:, None] + steps[None, :]).ravel()
    elif (
        "valid_time" in da_1d.coords
        and np.asarray(da_1d["valid_time"].values).size == vals.size
    ):
        vt_raw = da_1d["valid_time"].values
    else:
        vt_raw = da_1d["time"].values

    ts = pd.to_datetime(np.asarray(vt_raw).ravel(), utc=True)

    part = pd.DataFrame({"timestamp": ts, col_name: vals})
    return (
        part.dropna(subset=["timestamp"])
        .groupby("timestamp", as_index=False)
        .mean(numeric_only=True)
    )


sub_datasets = cfgrib.open_datasets(str(grib_path))
ds = xr.merge(sub_datasets, compat="override")

spatial_dims = [d for d in ("latitude", "longitude") if d in ds.dims]
t2m_var = "t2m" if "t2m" in ds else "2m_temperature"

# Räumlicher Durchschnitt über alle Gitterpunkte in BigBoxDE (in Kelvin)
t2m_spatial_mean = ds[t2m_var].mean(dim=spatial_dims, skipna=True)
df_hourly = (
    to_series_df(t2m_spatial_mean, "t2m_k")
    .sort_values("timestamp")
    .drop_duplicates(subset=["timestamp"])
    .reset_index(drop=True)
)

# Auf 15-Minuten-Raster erweitern: jeder Stundenwert wird in die 4 Viertelstunden (:00, :15, :30, :45) kopiert
start_ts = df_hourly["timestamp"].min()
end_ts = df_hourly["timestamp"].max()
grid_15m = pd.date_range(start=start_ts, end=end_ts, freq="15min", tz="UTC")

df_15m = (
    df_hourly.set_index("timestamp")
    .reindex(grid_15m)
    .ffill()
    .rename_axis("timestamp")
    .reset_index()
)
df_15m["t2m_c"] = df_15m["t2m_k"] - 273.15

out_csv.parent.mkdir(parents=True, exist_ok=True)
df_15m.to_csv(out_csv, index=False)

print("Gespeichert:", out_csv)
print("Spalten:", list(df_15m.columns))
print("Zeilen:", len(df_15m), "| Zeitraum:", df_15m["timestamp"].min(), "bis", df_15m["timestamp"].max())
print("NaN pro Spalte:\n", df_15m.isna().sum())
print(df_15m.head(12))