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
- **Distance features** (haversine) to hand-picked landmark coordinates (not part of the dataset), as hypotheses:
  Puerta del Sol (traffic in the centre), Barajas airport (aircraft emissions), nearest large park — Retiro / Casa de Campo
  (green areas dilute NO2). The data supports them only weakly (Spearman |ρ| ≤ 0.2 with mean NO2 per cell):
  the centre cell is average, the highest NO2 is at southern road hubs, so the distances get < 1 % of the importance.
- **Features**: sin/cos of hour, weekday, month; lags 1, 2, 3, 24, 168 h; rolling mean/std over 6 and 24 h ending at *t-1*;
  mean NO2 at *t-1* in ring-1 and ring-2 neighbour cells.
- **Validation** (20 % test): random rows; chronological (test 21 Oct – 31 Dec);
  spatial (north-east cluster = H3 res-5 parent with Barajas Pueblo, Urb. Embajada, Juan Carlos I).

## Results

| split | model | RMSE | MAE | R² |
|---|---|---:|---:|---:|
| random | Ridge | 7.72 | 5.00 | 0.850 |
| random | LightGBM | 6.69 | 4.24 | 0.887 |
| chronological | Ridge | 8.44 | 6.01 | 0.860 |
| chronological | LightGBM | 7.74 | 5.38 | 0.882 |
| spatial | Ridge | 9.04 | 5.84 | 0.790 |
| spatial | LightGBM | 8.61 | 5.43 | 0.809 |

Lag ablation (LightGBM, chronological): all 7.74 RMSE · no neighbour lags 7.92 · no own lags 10.77 · no lags 19.94.

- Random split is optimistic: temporally autocorrelated neighbours of each test hour are in training.
  Chronological R² looks high only because the winter test period has higher variance; RMSE/MAE are worse.
- Spatial hold-out is the hardest: the airport zone has its own emission pattern.
- LightGBM beats Ridge everywhere. `lag_1` dominates; neighbour lags add a small gain.
- Errors grow with the NO2 level (Spearman ρ = 0.57 between cell MAE and mean NO2): road hubs (Ramón y Cajal, Vallecas,
  Plaza Elíptica) are high, El Pardo (clean forest station) is lowest. The airport cells stand out beyond that
  (Urb. Embajada, Juan Carlos I: below-average NO2 but top-4 MAE). Centre and park cells are below the median error.

## Conclusion

The model is usable as a **short-term (1 h) nowcast at existing stations**: MAE ≈ 5.4 µg/m³ against a test-period mean of 33 µg/m³, mostly carried by persistence (`lag_1`). It lags sudden spikes by about an hour and degrades on
unseen territory, so it should not be used to map NO2 where there are no stations or to forecast further ahead
without weather (wind, inversions) and traffic inputs. Honest quality must be judged by the chronological / spatial
splits, not the random one.
