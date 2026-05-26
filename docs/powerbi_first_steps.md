# Power BI First Steps

This project now exports two CSV tables for Power BI from the existing
`all_triangle_chains.json` analysis cache.

## Why two tables?

We want to analyze **daily non-structural width**, not raw tick data directly.
That means we first collapse the minute-level chain results into:

1. a **daily summary table**
2. a **day x chain breakdown table**

This gives Power BI a clean star-like structure for filtering and drill-down.

## Structural-time rule used in the export

For now, a minute point is treated as **structural** and excluded from the
daily-width calculation when:

- it falls on **Saturday or Sunday** (UTC), or
- it falls on a **workday at or after 20:00 UTC**

All remaining minute points are treated as **non-structural**.

## Exported tables

### 1. `daily_width_features.csv`

One row per day.

Columns:

- `date`
- `num_points_non_structural`
- `num_cycles_total`
- `active_cycles_non_structural`
- `sum_rmsd`
- `gap`
- `most_positive_chain_label`
- `most_negative_chain_label`

Definitions:

- `sum_rmsd`
  Sum of per-chain RMSD values inside the non-structural time points of that day.
- `gap`
  Difference between the **largest chain daily mean** and the **smallest chain daily mean**
  for that same day, again using only non-structural time points.

### 2. `chain_day_features.csv`

One row per **day x chain**.

Columns:

- `date`
- `chain`
- `samples_non_structural`
- `mean_friction`
- `min_friction`
- `max_friction`
- `rmsd`

This is the drill-down table that explains *why* a day had a large `sum_rmsd`
or a large `gap`.

## How to generate the CSVs

Run:

```bash
.venv/bin/python3 -m src.powerbi_export_main
```

Output:

- `reports/powerbi_exports/daily_width_features.csv`
- `reports/powerbi_exports/chain_day_features.csv`

## First Power BI page to build

### Visual 1: Daily ranking

Use:

- Axis: `date`
- Column value: `sum_rmsd`
- Tooltip: `gap`, `most_positive_chain_label`, `most_negative_chain_label`

Purpose:
- Find days whose overall non-structural width was unusually large.

### Visual 2: Scatter

Use:

- X: `gap`
- Y: `sum_rmsd`
- Details: `date`

Purpose:
- Separate “internally noisy” days from “chain-divergent” days.

### Visual 3: Chain breakdown table

Use the second CSV and filter it by the selected day from Visual 1 or 2.

Show:

- `chain`
- `mean_friction`
- `rmsd`
- `min_friction`
- `max_friction`

Purpose:
- See which chains caused a large day-level signal.
