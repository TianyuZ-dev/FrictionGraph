from pathlib import Path

from src.analysis.reporting import write_spike_scan_report
from src.analysis.spike_scan_io import read_spike_scan_results


def main() -> None:
    json_path = Path("reports/six_month_spike_scan.json")
    report_path = Path("reports/six_month_spike_scan.html")
    csv_path = Path("reports/six_month_spike_scan.csv")

    dataset_name, summary, points = read_spike_scan_results(json_path)
    write_spike_scan_report(
        points=points,
        summary=summary,
        dataset_name=dataset_name,
        output_path=report_path,
        csv_path=csv_path,
    )

    print(f"Re-rendered spike scan HTML from: {json_path}")
    print(f"HTML report written to: {report_path}")
    print(f"CSV report written to: {csv_path}")


if __name__ == "__main__":
    main()
