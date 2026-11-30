from pathlib import Path

import pandas as pd
from huggingface_hub import hf_hub_download
from pyproj import Transformer

DATA = Path(__file__).resolve().parent.parent / "data"
REPO = "dmariaa70/METRAQ-Air-Quality"
YEAR = 2024
TARGET = "NO2"


def download(year: int = YEAR) -> Path:
    name = f"metraq_aq-{year}.csv"
    if not (DATA / name).exists():
        hf_hub_download(REPO, name, repo_type="dataset", local_dir=DATA)
    return DATA / name


def load_stations(year: int = YEAR) -> pd.DataFrame:
    """Hourly target values per station with lat/lon. Cached as parquet."""
    cache = DATA / f"{TARGET.lower()}_{year}.parquet"
    if cache.exists():
        return pd.read_parquet(cache)

    df = pd.read_csv(download(year), parse_dates=["entry_date"])
    df = df[df.magnitude_name == TARGET]
    to_wgs84 = Transformer.from_crs("EPSG:25830", "EPSG:4326", always_xy=True)
    df["lon"], df["lat"] = to_wgs84.transform(df.utm_x.values, df.utm_y.values)
    df = df.rename(columns={"entry_date": "time", "value": TARGET})
    df = df[["sensor_id", "sensor_name", "lat", "lon", "time", TARGET, "is_interpolated"]]
    df.to_parquet(cache, index=False)
    return df


if __name__ == "__main__":
    print(load_stations().describe(include="all"))
