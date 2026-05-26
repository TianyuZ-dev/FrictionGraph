from pathlib import Path

from src.analysis.explorer_io import read_explorer_results
from src.analysis.reporting import write_temporal_pattern_report
from src.analysis.temporal_pattern import analyze_weekday_hour_patterns


def main() -> None:
    input_path = Path("reports/friction_explorer.json")
    output_path = Path("reports/temporal_pattern_report.html")

    dataset_name, result = read_explorer_results(input_path)
    summary = analyze_weekday_hour_patterns(result.timeline_points)

    if summary is None:
        print("No temporal pattern summary could be computed.")
        return

    write_temporal_pattern_report(
        dataset_name=dataset_name,
        summary=summary,
        output_path=output_path,
    )

    print(f"Temporal pattern HTML written to: {output_path}")
    print(
        "Strongest cell: "
        f"{summary.strongest_cell.weekday_index=} "
        f"{summary.strongest_cell.hour=} "
        f"mean={summary.strongest_cell.mean_friction:.6f}"
    )


if __name__ == "__main__":
    main()
