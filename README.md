# FrictionGraph

FrictionGraph is a graph-based market structure research project for detecting structural friction in foreign exchange markets. It rebuilds latest-known tick states from Dukascopy data, scores directed triangular currency chains, and exports interpretable daily anomaly features for Tableau dashboards.

The project is not designed as an arbitrage signal generator. Its goal is to understand when cross-currency relationships become unusually stressed, thin, or structurally imbalanced.

## Project Highlights

- Built a Python data pipeline for downloading and storing Dukascopy tick data.
- Stored tick-level market data as partitioned Parquet files for reusable analysis.
- Prepared queryable DuckDB views over the local data lake.
- Reconstructed latest-known quote states at minute resolution.
- Scored directed triangular FX chains using friction and RMSD-based metrics.
- Exported analysis-ready CSV tables for Tableau dashboards.
- Built a personal portfolio presentation page and embedded Tableau dashboard.

## Tech Stack

| Area | Tools |
| --- | --- |
| Data ingestion | Python, Dukascopy tick data |
| Storage | Parquet, local data lake layout |
| Query layer | DuckDB, SQL |
| Analysis | Python, graph-based triangular chain scoring |
| Visualization | Tableau Public, HTML/CSS presentation page |
| Reporting | CSV exports, HTML reports, JSON checkpoints |

## Research Idea

The core idea is to model FX markets as a directed graph. Currency conversion paths can be compared through triangular chains, such as:

```text
JPY -> CHF -> SGD -> JPY
```

When the observed chain behavior becomes unusually wide or unstable, the project records that friction as a daily structural signal. These signals can then be used to study holiday liquidity effects, policy repricing events, and other market stress windows.

## Data Pipeline

The pipeline follows five main stages:

1. Download bid/ask tick data by instrument from Dukascopy.
2. Save chunked tick data as partitioned Parquet files.
3. Prepare DuckDB views over the Parquet data lake.
4. Reconstruct latest-known market states at each analysis timestamp.
5. Score directed triangular chains and export Tableau-ready CSV files.

## Main Commands

Prepare the local environment first, then run the project modules from the repository root.

```bash
python3 -m src.parquet_ingest_main
```

Downloads Dukascopy tick data and writes partitioned Parquet files.

```bash
python3 -m src.duckdb_prepare_main
```

Builds DuckDB views over the Parquet data lake.

```bash
python3 -m src.cycle_explorer_build_main
```

Runs the graph-based cycle explorer and writes JSON/HTML analysis outputs. This step supports checkpointing and can resume from an existing JSON output.

```bash
python3 -m src.tableau_export_main
```

Exports daily and chain-day CSV files for Tableau.

```bash
python3 -m src.tableau_route_export_main
```

Exports route-point CSV files for map-based Tableau views.

## Key Outputs

The main Tableau export files are written to:

```text
reports/powerbi_exports/daily_width_features_all.csv
reports/powerbi_exports/chain_day_features_all.csv
reports/powerbi_exports/daily_top_rmsd_route_points_all.csv
reports/powerbi_exports/chain_route_points_all.csv
```

The naming still includes `powerbi_exports` for historical reasons, but the current visualization workflow uses Tableau.

## Dashboard

The Tableau dashboard visualizes:

- Daily structural width over time.
- Width versus chain gap.
- Selected-day chain decomposition.
- Top chains ranked by RMSD.

The dashboard is embedded in the portfolio presentation page under:

```text
presentation/
```

and in the personal-site project page:

```text
/Users/zhaotianyu/Desktop/Projects/Personal_site/FrictionGraph/
```

## Case Studies

The current analysis focuses on three interpretive cases:

- Christmas liquidity peaks: repeated year-end liquidity effects in both 2024 and 2025.
- Good Friday overlap: 2024-03-29 and 2025-04-18 appear in a similar dashboard region.
- JPY policy repricing: 2025-11-28 to 2025-12-01 appears in 2025 but not 2024, helping separate it from recurring holiday effects.

## Repository Notes

Large local artifacts should usually be excluded from GitHub:

- `data_lake/`
- `data/*.duckdb`
- `data/*.db`
- large generated reports
- Python cache folders

The code, configuration files, documentation, and selected lightweight CSV/report samples are the most useful parts to publish.

## Future Work

- Add higher-quality market data sources beyond the current open Dukascopy feed.
- Extend the graph beyond FX into futures, crypto, and equity markets.
- Increase monitoring precision from daily summaries toward millisecond-level event detection.
- Use FrictionGraph as an event filter for news-driven trading research.
- Develop risk-warning views for regional or geopolitical market stress.

