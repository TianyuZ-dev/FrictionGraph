from pathlib import Path

from src.analysis.cycle_explorer_io import read_cycle_explorer_results
from src.analysis.powerbi_export import export_powerbi_tables


def main() -> None:
    input_path = Path("reports/all_triangle_chains_2025.json")
    output_dir = Path("reports/powerbi_exports")
    daily_output_path = output_dir / "daily_width_features_2025.csv"
    chain_output_path = output_dir / "chain_day_features_2025.csv"

    _, result = read_cycle_explorer_results(input_path)
    export_result = export_powerbi_tables(
        result=result,
        daily_output_path=daily_output_path,
        chain_output_path=chain_output_path,
    )

    print(f"Tableau daily table written to: {export_result.daily_output_path}")
    print(f"Tableau chain-day table written to: {export_result.chain_output_path}")
    print(f"Daily rows: {export_result.day_count}")
    print(f"Chain-day rows: {export_result.chain_day_count}")


if __name__ == "__main__":
    main()
