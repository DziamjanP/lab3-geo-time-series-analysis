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

1. [ ] Download script (`geots/data.py`), data → `./data` (gitignored).
2. [ ] Grid: stations → H3 res 7, mean NO2 per cell-hour, reindex full hourly range (fill gaps).
3. [ ] Distance features (haversine): city centre (Puerta del Sol), Barajas airport, nearest big park (Retiro / Casa de Campo).
4. [ ] Calendar sin/cos (hour, weekday, month); own lags (1, 2, 3, 24, 168 h); rolling mean/std (6, 24 h) shifted by 1 h;
   ring-1 / ring-2 neighbour mean at t-1.
5. [ ] Validation: random split vs chronological split (last 20 %) vs held-out spatial cluster.
6. [ ] Models: Ridge (scaled) and LightGBM on the same splits → metrics table (RMSE, MAE, R²).
7. [ ] Feature importance + ablation of lag groups (own lags, neighbour lags).
8. [ ] Maps: mean NO2 per hexagon, MAE per hexagon; explain worst zones.
9. [ ] Notebooks for each stage, `main.py` runs everything, README with results & conclusion.

## Log

- Explored 2024 file, chose target / resolution / clusters (above).
