from pathlib import Path
import cfgrib
import numpy as np
import pandas as pd
import xarray as xr

grib_path = Path("data/era5/BT__W2526__era5_wind_solar_BigBoxDE.grib")
if not grib_path.exists():
    fallback = Path("data/era5/BT__W2526__era5_wind_solar_W2526_BigBoxDE.grib")
    if fallback.exists():
        grib_path = fallback

out_csv = Path("data/era5/BT__W2526__era5_wind_solar_BigBoxDE_solar_split_wm2_15min.csv")


def solar_j_m2_to_w_m2(da: xr.DataArray) -> xr.DataArray:
    """Rechnet akkumulierte Strahlung [J/m²] in mittlere Leistungsdichte [W/m²] um."""
    if "step" in da.dims and da.sizes["step"] > 1:
        step_td = pd.to_timedelta(da["step"].values)
        diffs = pd.Series(step_td).diff()
        dt_sec = diffs.fillna(pd.Series([step_td[0]])).dt.total_seconds().to_numpy()
        dt_sec = pd.Series(dt_sec).where(dt_sec > 0, 3600.0).to_numpy()
        scale = xr.DataArray(dt_sec, dims=("step",), coords={"step": da["step"]})
        return da / scale

    if "step" in da.coords:
        step_sec = float(pd.to_timedelta(da["step"].values).total_seconds())
        return da / (step_sec if step_sec > 0 else 3600.0)

    return da / 3600.0


def to_series_df(da_2d_or_1d: xr.DataArray, col_name: str) -> pd.DataFrame:
    """Wandelt ein räumlich bereits gemitteltes DataArray in ein (timestamp, col_name)-DataFrame um."""
    vals = np.asarray(da_2d_or_1d.values).ravel()

    if "step" in da_2d_or_1d.dims and da_2d_or_1d.sizes["step"] > 1:
        if (
            "valid_time" in da_2d_or_1d.coords
            and np.asarray(da_2d_or_1d["valid_time"].values).size == vals.size
        ):
            vt_raw = da_2d_or_1d["valid_time"].values
        else:
            base_t = pd.to_datetime(da_2d_or_1d["time"].values).to_numpy(dtype="datetime64[ns]")
            steps = pd.to_timedelta(da_2d_or_1d["step"].values).to_numpy(dtype="timedelta64[ns]")
            vt_raw = (base_t[:, None] + steps[None, :]).ravel()
    elif (
        "valid_time" in da_2d_or_1d.coords
        and np.asarray(da_2d_or_1d["valid_time"].values).size == vals.size
    ):
        vt_raw = da_2d_or_1d["valid_time"].values
    else:
        vt_raw = da_2d_or_1d["time"].values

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

direct_raw = (
    ds["total_sky_direct_solar_radiation_at_surface"]
    if "total_sky_direct_solar_radiation_at_surface" in ds
    else ds["fdir"]
)
global_raw = (
    ds["surface_solar_radiation_downwards"]
    if "surface_solar_radiation_downwards" in ds
    else ds["ssrd"]
)

# Zuerst in W/m² umrechnen und diffusen Anteil ableiten (ssrd - fdir, mindestens 0)
global_wm2 = solar_j_m2_to_w_m2(global_raw)
direct_wm2 = solar_j_m2_to_w_m2(direct_raw)
diffuse_wm2 = (global_wm2 - direct_wm2).clip(min=0.0)

# Räumlich über alle Gitterpunkte mitteln
solar_global_mean = global_wm2.mean(dim=spatial_dims, skipna=True)
solar_direct_mean = direct_wm2.mean(dim=spatial_dims, skipna=True)
solar_diffuse_mean = diffuse_wm2.mean(dim=spatial_dims, skipna=True)

dfs = [
    to_series_df(solar_global_mean, "solar_global_wm2"),
    to_series_df(solar_direct_mean, "solar_direct_wm2"),
    to_series_df(solar_diffuse_mean, "solar_diffuse_wm2"),
]

for wind_var in ("u10", "v10"):
    if wind_var in ds:
        wind_mean = ds[wind_var].mean(dim=spatial_dims, skipna=True)
        dfs.append(to_series_df(wind_mean, wind_var))

df_hourly = dfs[0]
for part in dfs[1:]:
    df_hourly = pd.merge(df_hourly, part, on="timestamp", how="inner")

df_hourly = (
    df_hourly.sort_values("timestamp")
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

out_csv.parent.mkdir(parents=True, exist_ok=True)
df_15m.to_csv(out_csv, index=False)

print("Gespeichert:", out_csv)
print("Spalten:", list(df_15m.columns))
print("Zeilen:", len(df_15m), "| Zeitraum:", df_15m["timestamp"].min(), "bis", df_15m["timestamp"].max())
print("NaN pro Spalte:\n", df_15m.isna().sum())
print(df_15m.head(12))