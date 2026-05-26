from pathlib import Path

from src.analysis.explorer_io import read_explorer_results
from src.analysis.reporting import write_weekly_friction_explorer_report


def main() -> None:
    json_path = Path("reports/friction_weekly_explorer.json")
    html_path = Path("reports/friction_weekly_explorer.html")

    dataset_name, result = read_explorer_results(json_path)
    write_weekly_friction_explorer_report(
        dataset_name=dataset_name,
        summary=result.summary,
        timeline_points=result.timeline_points,
        top_points=result.top_points,
        output_path=html_path,
    )

    print(f"Re-rendered weekly explorer HTML from: {json_path}")
    print(f"Weekly explorer HTML written to: {html_path}")


if __name__ == "__main__":
    main()
