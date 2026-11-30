# Plan & Log

Task: `docs/task.pdf` (Lab 3, geo time-series). Scenario: **hourly NO2 forecasting (1 h ahead) for Madrid** on an H3 grid.

## Data findings (exploration, 2024 file)

- Source: METRAQ (Madrid City Council open data), one CSV per year, long format:
  `sensor_id, sensor_name, utm_x, utm_y (EPSG:25830), magnitude_name, entry_date, value, is_interpolated`.
- Only 2024 is used (~440 MB, full year = all seasons; all years together are ~7 GB).
- Target **NO2**: 24 stations, 8784 hourly values each, no gaps (≈1.2 % were already gap-filled by the authors).
  Station mean NO2 ranges 11 (El Pardo, forest) to 31 µg/m³ (Plaza Elíptica, traffic hub).
- H3 resolution check (stations → cells; cells whose ring holds another station cell):

  | res | edge km | cells | with ring-1 neighbour | with ring-2 neighbour |
  |----:|--------:|------:|----------------------:|----------------------:|
  | 6   | 3.7     | 9     | 9                     | 9                     |
  | 7   | 1.4     | 21    | 17                    | 20                    |
  | 8   | 0.5     | 23    | 4                     | 9                     |

  **Res 7 chosen**: keeps stations almost one-per-cell (res 6 merges 2–5 stations, losing local signal),
  while ring 1/2 neighbours still exist (res 8 leaves most cells isolated). 1.4 km edge ≈ urban station footprint.
- Spatial clusters = H3 res-5 parents → 4 groups. Held-out cluster: **north-east / airport**
  (Barajas Pueblo, Urb. Embajada, Juan Carlos I) — distinct area not like the rest.

## Steps

1. [x] Download script (`geots/data.py`), data → `./data` (gitignored).
2. [x] Grid: stations → H3 res 7, mean NO2 per cell-hour, reindex full hourly range (fill gaps).
3. [x] Distance features (haversine) to dataset stations: centre (Plaza del Carmen), airport (Barajas Pueblo),
   nearest park (Retiro / Casa de Campo), road hub (Plaza Elíptica).
4. [x] Calendar sin/cos (hour, weekday, month); own lags (1, 2, 3, 24, 168 h); rolling mean/std (6, 24 h) shifted by 1 h;
   ring-1 / ring-2 neighbour mean at t-1.
5. [x] Validation: random split vs chronological split (last 20 %) vs held-out spatial cluster.
6. [x] Models: Ridge (scaled) and LightGBM on the same splits → metrics table (RMSE, MAE, R²).
7. [x] Feature importance + ablation of lag groups (own lags, neighbour lags).
8. [x] Maps: mean NO2 per hexagon, MAE per hexagon; explain worst zones.
9. [x] Notebooks for each stage, `main.py` runs everything, README with results & conclusion.

## Log

- Explored 2024 file, chose target / resolution / clusters (above).
- Features: 180,936 rows (21 cells × hours after the first week dropped for `lag_168`). Leak check passes.
  4 of 21 cells have no ring-1 station → `ring1_mean` falls back to city mean (19 % of rows).
- Metrics (RMSE, LightGBM): random 6.69 < chronological 7.74 < spatial 8.61. Ridge worse everywhere.
  Chronological R² is inflated by higher test variance (std 22.6 vs 18.6 in train) — compare RMSE/MAE.
- Ablation: own lags are the core (+39 % RMSE without them); neighbour lags give −2 % RMSE; no lags → R² 0.22.
- Errors: highest in the airport cluster (Barajas Pueblo MAE 7.5), lowest at El Pardo (3.0).
  The forecast reacts to spikes ~1 h late (persistence).
- Maps are interactive plotly HTML (`reports/`); no Chrome on the machine for static PNG export.
- Maps mark the distance-feature points (Puerta del Sol, Barajas airport, Retiro, Casa de Campo) with a legend.
- Checked the distance hypotheses: weak link with mean NO2 (|ρ| ≤ 0.2); centre cell is average.
  Cell MAE follows the NO2 level (ρ = 0.57); the airport zone is the only POI area with excess error. Docs corrected.
- Points of interest switched from hand-picked coordinates to dataset stations; added road-hub distance
  (top NO2 stations before the test period). ρ = −0.56 with mean NO2, but metrics change ≤ 0.07 RMSE:
  static features only identify 21 cells, the lags already carry their level.
- Road hub reduced to Plaza Elíptica only: Villaverde / Vallecas are residential districts, their high NO2
  has no single clear source. ρ with mean NO2 drops to −0.35; metrics change ≤ 0.03 RMSE.
- Done. Results and conclusion in `README.md`.
