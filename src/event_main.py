from pathlib import Path

from src.analysis.baseline import compute_baseline_samples, summarize_baseline_samples
from src.analysis.reporting import write_event_comparison_report
from src.config.historical_config import get_event_window_by_name, load_baseline_windows
from src.db.database import get_connection, initialize_database


def main() -> None:
    initialize_database()
    connection = get_connection()

    baseline_windows = load_baseline_windows()
    event_window = get_event_window_by_name("us_china_tariff_shock")
    instruments = [instrument.name for instrument in event_window.instruments]

    baseline_samples = compute_baseline_samples(
        connection=connection,
        instruments=instruments,
        windows=baseline_windows,
        samples_per_window=100,
        seed=42,
    )
    baseline_summary = summarize_baseline_samples(baseline_samples)

    event_samples = compute_baseline_samples(
        connection=connection,
        instruments=instruments,
        windows=[event_window],
        samples_per_window=200,
        seed=99,
    )
    event_summary = summarize_baseline_samples(event_samples)

    print(f"Baseline samples computed: {len(baseline_samples)}")
    print(f"Event samples computed: {len(event_samples)}")

    if baseline_summary is None or event_summary is None:
        print("Could not compute both baseline and event summaries.")
        connection.close()
        return

    print(f"Baseline mean friction: {baseline_summary.mean_friction_score:.6f}")
    print(f"Event mean friction: {event_summary.mean_friction_score:.6f}")
    print(f"Baseline P05 friction: {baseline_summary.p05_friction_score:.6f}")
    print(f"Event P05 friction: {event_summary.p05_friction_score:.6f}")

    report_path = Path("reports/us_china_tariff_shock_report.html")
    write_event_comparison_report(
        baseline_samples=baseline_samples,
        baseline_summary=baseline_summary,
        event_samples=event_samples,
        event_summary=event_summary,
        event_name=event_window.name,
        output_path=report_path,
    )
    print(f"Event comparison HTML report written to: {report_path}")

    connection.close()


if __name__ == "__main__":
    main()
