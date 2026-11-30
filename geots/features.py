import h3
import numpy as np
import pandas as pd

from geots.data import load_stations

RES = 7  # ~1.4 km edge: about one station per cell, neighbours still present
CLUSTER_RES = 5  # parent cells used as spatial clusters
LAGS = [1, 2, 3, 24, 168]
WINDOWS = [6, 24]
POIS = {  # points of interest = dataset stations
    "center": ["Plaza del Carmen"],  # closest to Puerta del Sol
    "airport": ["Barajas Pueblo"],
    "park": ["Parque del Retiro", "Casa de Campo"],
    "road_hub": ["Plaza Elíptica", "Villaverde", "Vallecas"],  # top NO2 before the test period, besides the airport
}

GROUPS = {
    "distance": [f"dist_{p}_km" for p in POIS],
    "calendar": [f"{c}_{f}" for c in ("hour", "dow", "month") for f in ("sin", "cos")],
    "own_lags": [f"lag_{k}" for k in LAGS]
    + [f"roll_{s}_{w}" for w in WINDOWS for s in ("mean", "std")],
    "neighbour_lags": ["ring1_mean", "ring2_mean"],
}
FEATURES = [f for group in GROUPS.values() for f in group]


def haversine_km(lat1, lon1, lat2, lon2):
    lat1, lon1, lat2, lon2 = map(np.radians, (lat1, lon1, lat2, lon2))
    a = np.sin((lat2 - lat1) / 2) ** 2 + np.cos(lat1) * np.cos(lat2) * np.sin((lon2 - lon1) / 2) ** 2
    return 2 * 6371 * np.arcsin(np.sqrt(a))


def to_grid(stations: pd.DataFrame) -> pd.DataFrame:
    """Wide hourly table time x H3 cell with mean target; missing hours interpolated."""
    cells = [h3.latlng_to_cell(lat, lon, RES) for lat, lon in zip(stations.lat, stations.lon)]
    wide = stations.assign(h3=cells).pivot_table(index="time", columns="h3", values="NO2", aggfunc="mean")
    return wide.asfreq("h").interpolate(limit_direction="both")


def poi_points(stations: pd.DataFrame) -> pd.DataFrame:
    st = stations.drop_duplicates("sensor_id").set_index("sensor_name")
    rows = [(poi, name, st.lat[name], st.lon[name]) for poi, names in POIS.items() for name in names]
    return pd.DataFrame(rows, columns=["poi", "name", "lat", "lon"])


def cell_table(stations: pd.DataFrame) -> pd.DataFrame:
    """Static per-cell attributes: centre, names, cluster and distances to POIs."""
    st = stations.drop_duplicates("sensor_id")
    st = st.assign(h3=[h3.latlng_to_cell(lat, lon, RES) for lat, lon in zip(st.lat, st.lon)])
    cells = st.groupby("h3").sensor_name.agg(", ".join).rename("name").reset_index()
    cells["lat"], cells["lon"] = zip(*cells.h3.map(h3.cell_to_latlng))
    cells["cluster"] = cells.h3.map(lambda c: h3.cell_to_parent(c, CLUSTER_RES))
    for poi, points in poi_points(stations).groupby("poi"):
        dists = [haversine_km(cells.lat, cells.lon, lat, lon) for lat, lon in zip(points.lat, points.lon)]
        cells[f"dist_{poi}_km"] = np.min(dists, axis=0)
    return cells


def neighbour_mean(prev: pd.DataFrame, k: int) -> pd.DataFrame:
    """Mean of the previous-hour value over cells exactly k rings away (NaN if none)."""
    cols = set(prev.columns)
    return pd.DataFrame(
        {c: prev[[n for n in h3.grid_ring(c, k) if n in cols]].mean(axis=1) for c in prev.columns}
    )


def add_calendar(df: pd.DataFrame) -> pd.DataFrame:
    t = df.time.dt
    for name, value, period in (("hour", t.hour, 24), ("dow", t.dayofweek, 7), ("month", t.month - 1, 12)):
        df[f"{name}_sin"] = np.sin(2 * np.pi * value / period)
        df[f"{name}_cos"] = np.cos(2 * np.pi * value / period)
    return df


def build_dataset() -> pd.DataFrame:
    """One row per (cell, hour): target `y` and all features, using only past values."""
    stations = load_stations()
    wide = to_grid(stations)
    prev = wide.shift(1)  # everything below is known at t-1
    city = prev.mean(axis=1)

    feats = {"y": wide}
    feats |= {f"lag_{k}": wide.shift(k) for k in LAGS}
    for w in WINDOWS:
        feats[f"roll_mean_{w}"] = prev.rolling(w).mean()
        feats[f"roll_std_{w}"] = prev.rolling(w).std()
    for k in (1, 2):
        feats[f"ring{k}_mean"] = neighbour_mean(prev, k).where(lambda x: x.notna(), city, axis=0)

    df = pd.concat({name: f.stack() for name, f in feats.items()}, axis=1)
    df = df.rename_axis(["time", "h3"]).reset_index()
    df = df.merge(cell_table(stations), on="h3")
    return add_calendar(df).dropna().reset_index(drop=True)
