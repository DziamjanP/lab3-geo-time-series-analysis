import numpy as np
import pandas as pd
from lightgbm import LGBMRegressor
from sklearn.linear_model import Ridge
from sklearn.metrics import mean_absolute_error, r2_score, root_mean_squared_error
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import StandardScaler

from geots.features import FEATURES, GROUPS

SEED = 0
TEST_SHARE = 0.2
HOLDOUT_CLUSTER = "85390cb7fffffff"  # north-east: Barajas Pueblo, Urb. Embajada, Juan Carlos I

MODELS = {
    "Ridge": lambda: make_pipeline(StandardScaler(), Ridge(alpha=1.0)),
    "LightGBM": lambda: LGBMRegressor(n_estimators=300, learning_rate=0.05, random_state=SEED, verbose=-1),
}


def splits(df: pd.DataFrame) -> dict[str, pd.Series]:
    """Boolean test masks for the three validation strategies."""
    rng = np.random.default_rng(SEED)
    cutoff = df.time.quantile(1 - TEST_SHARE)
    return {
        "random": pd.Series(rng.random(len(df)) < TEST_SHARE, index=df.index),
        "chronological": df.time >= cutoff,
        "spatial": df.cluster == HOLDOUT_CLUSTER,
    }


def fit_predict(df, test, model="LightGBM", features=FEATURES):
    m = MODELS[model]().fit(df.loc[~test, features], df.loc[~test, "y"])
    return m, m.predict(df.loc[test, features])


def scores(y, pred) -> dict:
    return {"RMSE": root_mean_squared_error(y, pred), "MAE": mean_absolute_error(y, pred), "R2": r2_score(y, pred)}


def evaluate(df: pd.DataFrame) -> pd.DataFrame:
    """Metrics for every validation strategy x model."""
    rows = []
    for split, test in splits(df).items():
        for model in MODELS:
            _, pred = fit_predict(df, test, model)
            rows.append({"split": split, "model": model, **scores(df.y[test], pred)})
    return pd.DataFrame(rows)


def ablation(df: pd.DataFrame) -> pd.DataFrame:
    """Chronological-split LightGBM metrics without each group of spatio-temporal lags."""
    test = splits(df)["chronological"]
    lags = GROUPS["own_lags"] + GROUPS["neighbour_lags"]
    variants = {
        "all features": [],
        "no neighbour lags": GROUPS["neighbour_lags"],
        "no own lags": GROUPS["own_lags"],
        "no lags at all": lags,
    }
    rows = []
    for name, dropped in variants.items():
        features = [f for f in FEATURES if f not in dropped]
        _, pred = fit_predict(df, test, features=features)
        rows.append({"features": name, **scores(df.y[test], pred)})
    return pd.DataFrame(rows)


def importance(df: pd.DataFrame) -> pd.DataFrame:
    """LightGBM gain share and Ridge |standardised coef| share on the chronological train set."""
    test = splits(df)["chronological"]
    gbm, _ = fit_predict(df, test, "LightGBM")
    ridge, _ = fit_predict(df, test, "Ridge")
    imp = pd.DataFrame(
        {
            "LightGBM": gbm.booster_.feature_importance("gain"),
            "Ridge": np.abs(ridge[-1].coef_),
        },
        index=FEATURES,
    )
    return (imp / imp.sum()).sort_values("LightGBM", ascending=False)


def cell_errors(df: pd.DataFrame) -> pd.DataFrame:
    """Per-hexagon error of LightGBM on the chronological test period."""
    test = splits(df)["chronological"]
    _, pred = fit_predict(df, test)
    res = df[test].assign(abs_err=np.abs(df.y[test] - pred), err=pred - df.y[test])
    return (
        res.groupby(["h3", "name"])
        .agg(MAE=("abs_err", "mean"), bias=("err", "mean"), mean_NO2=("y", "mean"))
        .reset_index()
        .sort_values("MAE", ascending=False)
    )
