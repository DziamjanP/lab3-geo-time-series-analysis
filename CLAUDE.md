# CLAUDE.md

Educational lab: spatio-temporal NO2 forecasting for Madrid on an H3 grid (task: `docs/task.pdf`).

## Rules
- KISS / DRY. Do only what the task asks: no extra metrics, models or modules.
- Everything in English. Docs short. Code clean, few comments.
- Logic lives in `geots/`; notebooks import it and only explore / visualise; `main.py` runs the full pipeline.
- Keep `docs/PLAN.md` updated: tick steps, log findings.
- Commits: short messages, no co-author lines.

## Layout
- `geots/data.py` — download + load METRAQ NO2 (2024).
- `geots/features.py` — H3 grid, distances, calendar, lags, neighbours.
- `geots/models.py` — splits, models, metrics, importance, ablation.
- `geots/maps.py` — hexagon maps (plotly).
- `notebooks/01..04` — one per task stage.
- `data/` (gitignored) raw + features; `reports/` metrics tables and maps.

## Commands
- `uv sync` — install.
- `uv run main.py` — download (if missing) → features → metrics → maps.
- `uv run jupyter lab` — notebooks.
