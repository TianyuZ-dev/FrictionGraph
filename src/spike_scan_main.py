from datetime import datetime
from pathlib import Path
from time import monotonic

import duckdb

from src.analysis.reporting import write_spike_scan_report
from src.analysis.spike_scan_io import write_spike_scan_results
from src.analysis.spike_scan import scan_top_spikes_duckdb
from src.config.parquet_jobs import get_parquet_dataset_job_by_name


DUCKDB_PATH = Path("data/friction_graph.duckdb")
DEFAULT_DATASET_NAME = "fx_2024_2025"
DEFAULT_STEP_SECONDS = 60
DEFAULT_CHUNK_HOURS = 24
DEFAULT_TOP_K = 100


def main() -> None:
    dataset = get_parquet_dataset_job_by_name(DEFAULT_DATASET_NAME)
    instruments = [instrument.name for instrument in dataset.instruments]
    connection = duckdb.connect(str(DUCKDB_PATH), read_only=True)

    started_at = monotonic()

    def progress(processed: int, total: int) -> None:
        _render_progress(processed, total, started_at)

    top_points, summary = scan_top_spikes_duckdb(
        connection=connection,
        instruments=instruments,
        start=dataset.start,
        end=dataset.end,
        step_seconds=DEFAULT_STEP_SECONDS,
        chunk_hours=DEFAULT_CHUNK_HOURS,
        top_k=DEFAULT_TOP_K,
        progress_callback=progress,
    )
    print()

    if summary is None:
        print("No spike scan points could be computed.")
        connection.close()
        return

    print(f"Spike scan points computed: {summary.point_count}")
    print(f"Mean friction score: {summary.mean_friction_score:.6f}")
    print(f"Min friction score: {summary.min_friction_score:.6f}")
    print(f"Max friction score: {summary.max_friction_score:.6f}")

    json_path = Path("reports/six_month_spike_scan.json")
    report_path = Path("reports/six_month_spike_scan.html")
    csv_path = Path("reports/six_month_spike_scan.csv")
    write_spike_scan_results(
        points=top_points,
        summary=summary,
        dataset_name=dataset.name,
        output_path=json_path,
    )
    write_spike_scan_report(
        points=top_points,
        summary=summary,
        dataset_name=dataset.name,
        output_path=report_path,
        csv_path=csv_path,
    )
    print(f"Spike scan JSON written to: {json_path}")
    print(f"Spike scan HTML report written to: {report_path}")
    print(f"Spike scan CSV written to: {csv_path}")

    connection.close()


def _render_progress(processed: int, total: int, started_at: float) -> None:
    if total <= 0:
        return

    fraction = processed / total
    bar_width = 28
    filled = int(bar_width * fraction)
    bar = "#" * filled + "-" * (bar_width - filled)
    elapsed = max(monotonic() - started_at, 0.0)

    if processed > 0 and processed < total:
        remaining = (elapsed / processed) * (total - processed)
        eta = _format_duration(remaining)
    elif processed >= total:
        eta = "00:00:00"
    else:
        eta = "--:--:--"

    print(
        f"\r[{bar}] {processed}/{total} ({fraction * 100:5.1f}%) ETA {eta}",
        end="",
        flush=True,
    )


def _format_duration(seconds: float) -> str:
    total_seconds = max(int(seconds), 0)
    hours, remainder = divmod(total_seconds, 3600)
    minutes, secs = divmod(remainder, 60)
    return f"{hours:02d}:{minutes:02d}:{secs:02d}"


if __name__ == "__main__":
    main()
