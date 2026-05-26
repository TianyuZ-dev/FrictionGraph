from pathlib import Path

import duckdb


DUCKDB_PATH = Path("data/friction_graph.duckdb")


def main() -> None:
    connection = duckdb.connect(str(DUCKDB_PATH), read_only=True)

    total_rows = connection.execute(
        "SELECT COUNT(*) FROM fx_ticks"
    ).fetchone()[0]

    min_timestamp, max_timestamp = connection.execute(
        """
        SELECT
            CAST(MIN(timestamp_utc) AS VARCHAR),
            CAST(MAX(timestamp_utc) AS VARCHAR)
        FROM fx_ticks
        """
    ).fetchone()

    print("Parquet Dataset Summary")
    print(f"DuckDB file: {DUCKDB_PATH}")
    print(f"Total rows: {total_rows}")
    print(f"Global range: {min_timestamp} -> {max_timestamp}")
    print()
    print("By instrument:")

    rows = connection.execute(
        """
        SELECT
            instrument,
            COUNT(*) AS row_count,
            CAST(MIN(timestamp_utc) AS VARCHAR) AS min_ts,
            CAST(MAX(timestamp_utc) AS VARCHAR) AS max_ts
        FROM fx_ticks
        GROUP BY instrument
        ORDER BY instrument
        """
    ).fetchall()

    for instrument, row_count, min_ts, max_ts in rows:
        print(f"{instrument}:")
        print(f"  rows: {row_count}")
        print(f"  range: {min_ts} -> {max_ts}")

    connection.close()


if __name__ == "__main__":
    main()
