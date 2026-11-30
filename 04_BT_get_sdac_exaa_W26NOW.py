from datetime import timedelta
import os
import xml.etree.ElementTree as ET
from dotenv import load_dotenv
from entsoe import EntsoeRawClient
import pandas as pd

load_dotenv()
raw = EntsoeRawClient(api_key=os.getenv("ENTSOE_API_KEY"))

start = pd.Timestamp("2026-10-27 00:00", tz="UTC")
end = pd.Timestamp("2026-11-27 00:00", tz="UTC")  # exklusiv -> letzter Slot 23:45 UTC

xml_bytes = raw.query_day_ahead_prices(
    "DE_LU",
    start=start - timedelta(days=1),
    end=end + timedelta(days=1),
)
root = ET.fromstring(xml_bytes)
ns = {"ns": root.tag.split("}")[0].strip("{")}

rows_by_seq = {"1": {}, "2": {}}
for ts in root.findall(".//ns:TimeSeries", ns):
  seq = (
      ts.findtext(
          ".//ns:classificationSequence_AttributeInstanceComponent.position",
          namespaces=ns,
      )
      or "1"
  )
  if seq not in rows_by_seq:
    continue
  for period in ts.findall(".//ns:Period", ns):
    if period.findtext("ns:resolution", namespaces=ns) != "PT15M":
      continue
    t0 = pd.Timestamp(
        period.findtext("ns:timeInterval/ns:start", namespaces=ns)
    ).tz_convert("UTC")
    for pt in period.findall("ns:Point", ns):
      pos = int(pt.findtext("ns:position", namespaces=ns)) - 1
      val = float(pt.findtext("ns:price.amount", namespaces=ns))
      rows_by_seq[seq][t0 + pos * timedelta(minutes=15)] = val

full_idx = pd.date_range(start, end, freq="15min", tz="UTC", inclusive="left")


def to_series(d, name):
  s = pd.Series(d, name=name, dtype="float64").sort_index()
  s = s[~s.index.duplicated(keep="first")].reindex(full_idx).ffill().bfill()
  s.index.name = "timestamp_UTC"
  return s


s_sdac = to_series(rows_by_seq["1"], "price_sdac_W26toNOW_eur_mwh")
s_exaa = to_series(rows_by_seq["2"], "price_exaa_W26toNOW_eur_mwh")

df = pd.concat([s_sdac, s_exaa], axis=1)
df.to_csv("historic_prices_sdac_exaa_de_lu_W26toNOW_eur_mwh.csv")