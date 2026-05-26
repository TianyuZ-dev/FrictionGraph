import csv
from collections import defaultdict
from dataclasses import dataclass
from datetime import datetime, timezone
from math import sqrt
from pathlib import Path

from src.analysis.cycle_explorer import CycleExplorerResult


@dataclass(frozen=True)
class PowerBIExportResult:
    daily_output_path: Path
    chain_output_path: Path
    day_count: int
    chain_day_count: int


def export_powerbi_tables(
    result: CycleExplorerResult,
    daily_output_path: Path,
    chain_output_path: Path,
) -> PowerBIExportResult:
    daily_output_path.parent.mkdir(parents=True, exist_ok=True)
    chain_output_path.parent.mkdir(parents=True, exist_ok=True)

    cycle_labels = result.cycle_labels
    points = result.points

    daily_chain_values: dict[str, dict[str, list[float]]] = defaultdict(lambda: defaultdict(list))
    daily_point_counts: dict[str, int] = defaultdict(int)

    for point in points:
        analysis_time = _ensure_utc(point.analysis_time)
        date_key = analysis_time.date().isoformat()

        if _is_structural_time(analysis_time):
            continue

        daily_point_counts[date_key] += 1
        for cycle_label in cycle_labels:
            raw_score = point.scores.get(cycle_label)
            if raw_score is None:
                continue
            daily_chain_values[date_key][cycle_label].append(_friction_value(raw_score))

    chain_day_rows = []
    daily_rows = []

    for date_key in sorted(daily_chain_values.keys()):
        per_chain_stats = []
        for cycle_label in cycle_labels:
            values = daily_chain_values[date_key].get(cycle_label, [])
            stats = _compute_series_stats(values)
            per_chain_stats.append((cycle_label, stats))
            chain_day_rows.append(
                {
                    "date": date_key,
                    "chain": cycle_label,
                    "samples_non_structural": stats["samples"],
                    "mean_friction": _format_or_blank(stats["mean"]),
                    "min_friction": _format_or_blank(stats["min"]),
                    "max_friction": _format_or_blank(stats["max"]),
                    "rmsd": _format_or_blank(stats["rmsd"]),
                }
            )

        valid_means = [(label, stats["mean"]) for label, stats in per_chain_stats if stats["mean"] is not None]
        valid_rmsd = [stats["rmsd"] for _, stats in per_chain_stats if stats["rmsd"] is not None]

        gap = None
        most_positive_chain_label = ""
        most_negative_chain_label = ""
        if valid_means:
            most_positive_chain_label, most_positive_value = max(valid_means, key=lambda item: item[1])
            most_negative_chain_label, most_negative_value = min(valid_means, key=lambda item: item[1])
            gap = most_positive_value - most_negative_value

        sum_rmsd = sum(valid_rmsd) if valid_rmsd else None

        daily_rows.append(
            {
                "date": date_key,
                "num_points_non_structural": daily_point_counts.get(date_key, 0),
                "num_cycles_total": len(cycle_labels),
                "active_cycles_non_structural": len(valid_means),
                "sum_rmsd": _format_or_blank(sum_rmsd),
                "gap": _format_or_blank(gap),
                "most_positive_chain_label": most_positive_chain_label,
                "most_negative_chain_label": most_negative_chain_label,
            }
        )

    _write_csv(
        daily_output_path,
        [
            "date",
            "num_points_non_structural",
            "num_cycles_total",
            "active_cycles_non_structural",
            "sum_rmsd",
            "gap",
            "most_positive_chain_label",
            "most_negative_chain_label",
        ],
        daily_rows,
    )
    _write_csv(
        chain_output_path,
        [
            "date",
            "chain",
            "samples_non_structural",
            "mean_friction",
            "min_friction",
            "max_friction",
            "rmsd",
        ],
        chain_day_rows,
    )

    return PowerBIExportResult(
        daily_output_path=daily_output_path,
        chain_output_path=chain_output_path,
        day_count=len(daily_rows),
        chain_day_count=len(chain_day_rows),
    )


def _compute_series_stats(values: list[float]) -> dict[str, float | int | None]:
    if not values:
        return {
            "samples": 0,
            "mean": None,
            "min": None,
            "max": None,
            "rmsd": None,
        }

    mean_value = sum(values) / len(values)
    min_value = min(values)
    max_value = max(values)
    rmsd_value = sqrt(sum((value - mean_value) ** 2 for value in values) / len(values))

    return {
        "samples": len(values),
        "mean": mean_value,
        "min": min_value,
        "max": max_value,
        "rmsd": rmsd_value,
    }


def _write_csv(path: Path, fieldnames: list[str], rows: list[dict]) -> None:
    with path.open("w", newline="", encoding="utf-8") as handle:
        writer = csv.DictWriter(handle, fieldnames=fieldnames)
        writer.writeheader()
        writer.writerows(rows)


def _ensure_utc(value: datetime) -> datetime:
    if value.tzinfo is None:
        return value.replace(tzinfo=timezone.utc)
    return value.astimezone(timezone.utc)


def _is_structural_time(value: datetime) -> bool:
    weekday = value.weekday()
    if weekday >= 5:
        return True
    return value.hour >= 20


def _friction_value(raw_score: float) -> float:
    return -abs(raw_score)


def _format_or_blank(value: float | None) -> str:
    if value is None:
        return ""
    return f"{value:.12f}"
