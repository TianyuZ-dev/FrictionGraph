from pathlib import Path

from src.analysis.cycle_explorer_io import read_cycle_explorer_results
from src.analysis.reporting import write_cycle_explorer_report


def main() -> None:
    json_path = Path("reports/all_triangle_chains.json")
    html_path = Path("reports/all_triangle_chains.html")

    dataset_name, result = read_cycle_explorer_results(json_path)
    write_cycle_explorer_report(
        dataset_name=dataset_name,
        cycle_labels=result.cycle_labels,
        summary=result.summary,
        points=result.points,
        output_path=html_path,
    )

    print(f"Re-rendered cycle explorer HTML from: {json_path}")
    print(f"Cycle explorer HTML written to: {html_path}")


if __name__ == "__main__":
    main()
