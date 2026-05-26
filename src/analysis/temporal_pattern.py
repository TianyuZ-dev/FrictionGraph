from dataclasses import dataclass
from statistics import mean

from src.analysis.spike_scan import TimelinePoint


WEEKDAY_LABELS = [
    "Mon",
    "Tue",
    "Wed",
    "Thu",
    "Fri",
    "Sat",
    "Sun",
]


@dataclass
class TemporalCell:
    weekday_index: int
    hour: int
    count: int
    mean_friction: float
    min_friction: float
    p05_friction: float
    severe_share: float


@dataclass
class TemporalPatternSummary:
    point_count: int
    severe_threshold: float
    strongest_cell: TemporalCell
    weakest_cell: TemporalCell
    cells: list[TemporalCell]


def analyze_weekday_hour_patterns(
    timeline_points: list[TimelinePoint],
) -> TemporalPatternSummary | None:
    if not timeline_points:
        return None

    all_scores = sorted(point.friction_score for point in timeline_points)
    severe_threshold = _quantile(all_scores, 0.05)

    buckets: dict[tuple[int, int], list[float]] = {}
    severe_counts: dict[tuple[int, int], int] = {}

    for point in timeline_points:
        dt = point.analysis_time
        key = (dt.weekday(), dt.hour)
        buckets.setdefault(key, []).append(point.friction_score)
        if point.friction_score <= severe_threshold:
            severe_counts[key] = severe_counts.get(key, 0) + 1

    cells: list[TemporalCell] = []
    for weekday_index in range(7):
        for hour in range(24):
            key = (weekday_index, hour)
            scores = buckets.get(key, [])
            if not scores:
                continue

            sorted_scores = sorted(scores)
            count = len(sorted_scores)
            cells.append(
                TemporalCell(
                    weekday_index=weekday_index,
                    hour=hour,
                    count=count,
                    mean_friction=mean(sorted_scores),
                    min_friction=min(sorted_scores),
                    p05_friction=_quantile(sorted_scores, 0.05),
                    severe_share=severe_counts.get(key, 0) / count,
                )
            )

    strongest_cell = min(cells, key=lambda cell: cell.mean_friction)
    weakest_cell = max(cells, key=lambda cell: cell.mean_friction)

    return TemporalPatternSummary(
        point_count=len(timeline_points),
        severe_threshold=severe_threshold,
        strongest_cell=strongest_cell,
        weakest_cell=weakest_cell,
        cells=cells,
    )


def _quantile(sorted_values: list[float], q: float) -> float:
    if not sorted_values:
        raise ValueError("sorted_values must not be empty")

    if len(sorted_values) == 1:
        return sorted_values[0]

    position = (len(sorted_values) - 1) * q
    lower = int(position)
    upper = min(lower + 1, len(sorted_values) - 1)
    weight = position - lower
    return (
        sorted_values[lower] * (1.0 - weight)
        + sorted_values[upper] * weight
    )
