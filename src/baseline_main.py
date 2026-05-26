from pathlib import Path

from src.analysis.baseline import (
    compute_baseline_samples,
    summarize_baseline_samples,
)
from src.analysis.reporting import write_baseline_report
from src.config.historical_config import load_baseline_windows
from src.db.database import get_connection, initialize_database


def main() -> None:
    initialize_database()
    connection = get_connection()

    windows = load_baseline_windows()
    instruments = [instrument.name for instrument in windows[0].instruments]

    samples = compute_baseline_samples(
        connection=connection,
        instruments=instruments,
        windows=windows,
        samples_per_window=100,
        seed=42,
    )
    summary = summarize_baseline_samples(samples)

    print(f"Baseline samples computed: {len(samples)}")

    if summary is None:
        print("No baseline samples could be computed.")
        connection.close()
        return

    print(f"Mean friction score: {summary.mean_friction_score:.6f}")
    print(f"Min friction score: {summary.min_friction_score:.6f}")
    print(f"Max friction score: {summary.max_friction_score:.6f}")
    print(f"P05 friction score: {summary.p05_friction_score:.6f}")
    print(f"P50 friction score: {summary.p50_friction_score:.6f}")
    print(f"P95 friction score: {summary.p95_friction_score:.6f}")

    report_path = Path("reports/baseline_report.html")
    write_baseline_report(
        samples=samples,
        summary=summary,
        output_path=report_path,
    )
    print(f"Baseline HTML report written to: {report_path}")

    connection.close()


if __name__ == "__main__":
    main()
