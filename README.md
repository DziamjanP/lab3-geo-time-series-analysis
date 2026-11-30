# Lab 3 — Spatio-temporal NO2 forecasting in Madrid (H3)

Forecast hourly NO2 (µg/m³) one hour ahead for each H3 hexagon with a monitoring station.
Data: [METRAQ Air Quality](https://huggingface.co/datasets/dmariaa70/METRAQ-Air-Quality), year 2024, 24 stations.
Task: `docs/task.pdf`. Plan and log: `docs/PLAN.md`.

## Run

```bash
uv sync
uv run main.py          # downloads data/ (~440 MB), writes reports/
uv run jupyter lab      # notebooks/01..04
```

| Path | Content |
|---|---|
| `geots/` | data loading, features, models, maps |
| `notebooks/01_data_and_grid` | EDA, H3 resolution, grid, distances, NO2 map |
| `notebooks/02_features` | lags, rolling stats, neighbours, calendar, leak check |
| `notebooks/03_validation` | random vs chronological vs spatial split |
| `notebooks/04_models_and_errors` | importance, lag ablation, error map |
| `reports/` | metrics tables (csv) and maps (`map_no2.html`, `map_errors.html`) |

## Choices

- **H3 resolution 7** (edge ≈ 1.4 km): 24 stations → 21 cells, 17 have a station cell in ring 1.
  Res 6 merges up to 5 stations into one cell; at res 8 most cells have no neighbours.
- **Distance features** (haversine) to dataset stations as points of interest, each a hypothesis:
  centre — Plaza del Carmen, next to Puerta del Sol (traffic); airport — Barajas Pueblo (aircraft emissions);
  nearest park — Parque del Retiro / Casa de Campo (green areas dilute NO2); nearest road hub — Plaza Elíptica /
  Villaverde / Vallecas (highest NO2 before the test period, besides the airport).
  Only the road-hub distance tracks mean NO2 per cell (Spearman ρ = −0.56, partly by construction; others |ρ| ≤ 0.13).
  Adding it changed no metric by more than 0.07 RMSE: the 21 cells are already told apart by the other features,
  and the lags carry each cell's level, so all distances together get < 1 % of the importance.
- **Features**: sin/cos of hour, weekday, month; lags 1, 2, 3, 24, 168 h; rolling mean/std over 6 and 24 h ending at *t-1*;
  mean NO2 at *t-1* in ring-1 and ring-2 neighbour cells.
- **Validation** (20 % test): random rows; chronological (test 21 Oct – 31 Dec);
  spatial (north-east cluster = H3 res-5 parent with Barajas Pueblo, Urb. Embajada, Juan Carlos I).

## Results

| split | model | RMSE | MAE | R² |
|---|---|---:|---:|---:|
| random | Ridge | 7.71 | 5.01 | 0.850 |
| random | LightGBM | 6.70 | 4.25 | 0.887 |
| chronological | Ridge | 8.42 | 6.00 | 0.860 |
| chronological | LightGBM | 7.75 | 5.38 | 0.882 |
| spatial | Ridge | 9.01 | 5.91 | 0.791 |
| spatial | LightGBM | 8.63 | 5.46 | 0.809 |

Lag ablation (LightGBM, chronological): all 7.75 RMSE · no neighbour lags 7.90 · no own lags 10.75 · no lags 19.98.

- Random split is optimistic: temporally autocorrelated neighbours of each test hour are in training.
  Chronological R² looks high only because the winter test period has higher variance; RMSE/MAE are worse.
- Spatial hold-out is the hardest: the airport zone has its own emission pattern.
- LightGBM beats Ridge everywhere. `lag_1` dominates; neighbour lags add a small gain.
- Errors grow with the NO2 level (Spearman ρ = 0.57 between cell MAE and mean NO2): road hubs (Ramón y Cajal, Vallecas,
  Plaza Elíptica) are high, El Pardo (clean forest station) is lowest. The airport cells stand out beyond that
  (Urb. Embajada, Juan Carlos I: below-average NO2 but top-4 MAE). Centre and park cells are below the median error;
  road hubs are high only through their level.

## Conclusion

The model is usable as a **short-term (1 h) nowcast at existing stations**: MAE ≈ 5.4 µg/m³ against a test-period mean of 33 µg/m³, mostly carried by persistence (`lag_1`). It lags sudden spikes by about an hour and degrades on
unseen territory, so it should not be used to map NO2 where there are no stations or to forecast further ahead
without weather (wind, inversions) and traffic inputs. Honest quality must be judged by the chronological / spatial
splits, not the random one.
