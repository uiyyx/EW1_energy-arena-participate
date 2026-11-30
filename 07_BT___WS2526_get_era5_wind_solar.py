import calendar
import os
from pathlib import Path
import cdsapi

os.environ.setdefault("CDSAPI_RC", ".cdsapirc")

out_dir = Path("data/era5")
out_dir.mkdir(parents=True, exist_ok=True)

# Frei wählbarer Dateiname für den kompletten Download
filename = "BT__W2526__era5_wind_solar_W2526_BigBoxDE.grib"
target_file = out_dir / filename

month_windows = [
    (2025, 10, 27, 31),
    (2025, 11, 1, 30),
    (2025, 12, 1, 31),
    (2026, 1, 1, 31),
    (2026, 2, 1, 28),
    (2026, 3, 1, 27),
]

years = sorted({str(y) for y, _, _, _ in month_windows})
months = sorted({f"{m:02d}" for _, m, _, _ in month_windows})

all_days = set()
for y, m, start_d, end_d in month_windows:
    max_d = calendar.monthrange(y, m)[1]
    for d in range(start_d, min(end_d, max_d) + 1):
        all_days.add(f"{d:02d}")

dataset = "reanalysis-era5-single-levels"
request = {
    "product_type": ["reanalysis"],
    "variable": [
        "10m_u_component_of_wind",
        "10m_v_component_of_wind",
        "total_sky_direct_solar_radiation_at_surface",
        "surface_solar_radiation_downwards",
    ],
    "year": years,
    "month": months,
    "day": sorted(all_days),
    "time": [f"{h:02d}:00" for h in range(24)],
    "data_format": "grib",
    "download_format": "unarchived",
    "area": [55.2, 5.7, 47.2, 15.2],
}

client = cdsapi.Client()
client.retrieve(dataset, request).download(str(target_file))