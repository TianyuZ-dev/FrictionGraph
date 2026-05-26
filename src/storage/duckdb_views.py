from pathlib import Path

import duckdb


def prepare_duckdb_views(
    parquet_root: Path,
    duckdb_path: Path = Path("data/friction_graph.duckdb"),
) -> Path:
    duckdb_path.parent.mkdir(parents=True, exist_ok=True)
    parquet_glob = str(parquet_root / "**/*.parquet")

    connection = duckdb.connect(str(duckdb_path))
    connection.execute(
        f"""
        CREATE OR REPLACE VIEW fx_ticks AS
        SELECT *
        FROM read_parquet('{parquet_glob}', hive_partitioning = true)
        """
    )
    connection.close()
    return duckdb_path
