from pathlib import Path

from src.config.parquet_jobs import load_parquet_dataset_jobs
from src.storage.duckdb_views import prepare_duckdb_views


def main() -> None:
    jobs = load_parquet_dataset_jobs()

    for job in jobs:
        duckdb_path = prepare_duckdb_views(
            parquet_root=job.output_root,
            duckdb_path=Path("data/friction_graph.duckdb"),
        )
        print(f"Prepared DuckDB view for dataset: {job.name}")
        print(f"DuckDB file: {duckdb_path}")


if __name__ == "__main__":
    main()
