from datetime import timedelta
from pathlib import Path
from time import monotonic

import duckdb

from src.analysis.cycle_explorer import scan_cycle_explorer_duckdb
from src.analysis.cycle_explorer_io import (
    read_cycle_explorer_results,
    write_cycle_explorer_results,
)
from src.analysis.reporting import write_cycle_explorer_report
from src.config.parquet_jobs import get_parquet_dataset_job_by_name


DUCKDB_PATH = Path("data/friction_graph.duckdb")
DEFAULT_DATASET_NAME = "fx_2024_2025"
DEFAULT_STEP_SECONDS = 60
DEFAULT_CHUNK_HOURS = 24


def main() -> None:
    dataset = get_parquet_dataset_job_by_name(DEFAULT_DATASET_NAME)
    connection = duckdb.connect(str(DUCKDB_PATH), read_only=True)
    started_at = monotonic()
    json_path = Path("reports/all_triangle_chains_2025.json")
    html_path = Path("reports/all_triangle_chains_2025.html")
    initial_points = []
    existing_complete_result = None
    scan_start = dataset.start

    if json_path.exists():
        existing_dataset_name, existing_result = read_cycle_explorer_results(json_path)
        if (
            existing_dataset_name == dataset.name
            and existing_result.summary is not None
            and existing_result.summary.step_seconds == DEFAULT_STEP_SECONDS
            and existing_result.summary.start == dataset.start
        ):
            initial_points = existing_result.points
            scan_start = existing_result.summary.end + timedelta(
                seconds=DEFAULT_STEP_SECONDS,
            )
            if existing_result.summary.end >= dataset.end:
                existing_complete_result = existing_result
            print(f"Resuming from checkpoint: {json_path}")
            print(f"Existing points: {len(initial_points)}")
            print(f"Next analysis time: {scan_start.isoformat()}")
        else:
            print(f"Ignoring incompatible checkpoint: {json_path}")

    if scan_start > dataset.end:
        print("Checkpoint already covers the configured date range.")
        if existing_complete_result is not None and existing_complete_result.summary is not None:
            write_cycle_explorer_report(
                dataset_name=dataset.name,
                cycle_labels=existing_complete_result.cycle_labels,
                summary=existing_complete_result.summary,
                points=existing_complete_result.points,
                output_path=html_path,
            )
            print(f"Cycle explorer HTML written to: {html_path}")
        connection.close()
        return

    def progress(processed: int, total: int) -> None:
        _render_progress(processed, total, started_at)

    def checkpoint(result) -> None:
        write_cycle_explorer_results(
            result=result,
            dataset_name=dataset.name,
            output_path=json_path,
        )

    def chunk_status(chunk_start, chunk_end) -> None:
        print(
            "\nScanning chunk: "
            f"{chunk_start.isoformat()} -> {chunk_end.isoformat()}",
            flush=True,
        )

    result = scan_cycle_explorer_duckdb(
        connection=connection,
        instruments=dataset.instruments,
        start=scan_start,
        end=dataset.end,
        step_seconds=DEFAULT_STEP_SECONDS,
        chunk_hours=DEFAULT_CHUNK_HOURS,
        progress_callback=progress,
        initial_points=initial_points,
        summary_start=dataset.start,
        checkpoint_callback=checkpoint,
        chunk_callback=chunk_status,
    )
    print()

    if result.summary is None:
        print("No cycle explorer points could be computed.")
        connection.close()
        return

    write_cycle_explorer_results(
        result=result,
        dataset_name=dataset.name,
        output_path=json_path,
    )
    write_cycle_explorer_report(
        dataset_name=dataset.name,
        cycle_labels=result.cycle_labels,
        summary=result.summary,
        points=result.points,
        output_path=html_path,
    )

    print(f"Cycle explorer points computed: {result.summary.point_count}")
    print(f"Cycle explorer JSON written to: {json_path}")
    print(f"Cycle explorer HTML written to: {html_path}")

    connection.close()


def _render_progress(processed: int, total: int, started_at: float) -> None:
    if total <= 0:
        return

    fraction = processed / total
    bar_width = 28
    filled = int(bar_width * fraction)
    bar = "#" * filled + "-" * (bar_width - filled)
    elapsed = max(monotonic() - started_at, 0.0)

    if 0 < processed < total:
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
