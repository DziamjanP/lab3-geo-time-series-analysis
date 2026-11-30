"""Full pipeline: data -> features -> validation & models -> reports/ (tables and maps)."""

from pathlib import Path

import pandas as pd

from geots import models
from geots.features import build_dataset
from geots.maps import hex_map

REPORTS = Path(__file__).resolve().parent / "reports"


def save(table: pd.DataFrame, name: str, index: bool = False):
    table.round(3).to_csv(REPORTS / f"{name}.csv", index=index)
    print(f"\n{name}\n{table.round(3).to_string(index=index)}")


def main():
    REPORTS.mkdir(exist_ok=True)
    df = build_dataset()

    save(models.evaluate(df), "metrics")
    save(models.ablation(df), "ablation")
    save(models.importance(df), "importance", index=True)
    errors = models.cell_errors(df)
    save(errors, "cell_errors")

    target = df.groupby(["h3", "name"]).y.mean().rename("NO2").reset_index()
    hex_map(target, "NO2", "Mean NO2 2024, µg/m³").write_html(REPORTS / "map_no2.html", include_plotlyjs="cdn")
    hex_map(errors, "MAE", "LightGBM MAE, chronological test (Oct–Dec)").write_html(
        REPORTS / "map_errors.html", include_plotlyjs="cdn"
    )


if __name__ == "__main__":
    main()
