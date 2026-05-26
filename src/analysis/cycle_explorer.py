from dataclasses import dataclass
from datetime import UTC, datetime, timedelta

import duckdb

from src.analysis.spike_scan import (
    SpikeScanSummary,
    _fetch_latest_records_for_times,
    _generate_times_for_range,
    _normalize_instrument_name,
)
from src.data.market_record import MarketRecord
from src.graph.graph_builder import build_graph
from src.graph.path_search import find_triangle_cycles
from src.graph.scoring import analyze_triangle_cycle


@dataclass
class CycleTimelinePoint:
    analysis_time: datetime
    scores: dict[str, float]


@dataclass
class CycleExplorerResult:
    cycle_labels: list[str]
    points: list[CycleTimelinePoint]
    summary: SpikeScanSummary | None


def scan_cycle_explorer_duckdb(
    connection: duckdb.DuckDBPyConnection,
    instruments,
    start: datetime,
    end: datetime,
    step_seconds: int,
    chunk_hours: int,
    progress_callback=None,
    initial_points: list[CycleTimelinePoint] | None = None,
    summary_start: datetime | None = None,
    checkpoint_callback=None,
    chunk_callback=None,
) -> CycleExplorerResult:
    instrument_keys = [_normalize_instrument_name(instrument.name) for instrument in instruments]
    cycle_labels = _discover_cycle_labels(instruments)
    summary_start = summary_start or start
    total_steps = int(((end - summary_start).total_seconds() // step_seconds) + 1)
    processed_steps = max(
        int(((start - summary_start).total_seconds() // step_seconds)),
        0,
    )

    points_by_time: dict[datetime, CycleTimelinePoint] = {}
    for point in initial_points or []:
        points_by_time[point.analysis_time] = point

    points: list[CycleTimelinePoint] = [
        points_by_time[key]
        for key in sorted(points_by_time.keys())
    ]
    sum_friction = 0.0
    min_friction = None
    max_friction = None
    point_count = 0

    for point in points:
        if not point.scores:
            continue
        worst_friction = min(-abs(score) for score in point.scores.values())
        point_count += 1
        sum_friction += worst_friction
        min_friction = worst_friction if min_friction is None else min(min_friction, worst_friction)
        max_friction = worst_friction if max_friction is None else max(max_friction, worst_friction)

    chunk_start = start
    chunk_delta = timedelta(hours=chunk_hours)

    while chunk_start <= end:
        chunk_end = min(chunk_start + chunk_delta, end)
        if chunk_callback is not None:
            chunk_callback(chunk_start, chunk_end)
        analysis_times = _generate_times_for_range(
            start=chunk_start,
            end=chunk_end,
            step_seconds=step_seconds,
        )
        records_by_time = _fetch_latest_records_for_times(
            connection=connection,
            instrument_keys=instrument_keys,
            analysis_times=analysis_times,
        )

        for analysis_time in analysis_times:
            records = records_by_time.get(analysis_time, [])

            if len(records) >= 3:
                cycle_scores = _compute_cycle_scores(records)
                if cycle_scores:
                    point = CycleTimelinePoint(
                        analysis_time=analysis_time,
                        scores=cycle_scores,
                    )
                    points_by_time[analysis_time] = point
                    points.append(point)
                    worst_friction = min(-abs(score) for score in cycle_scores.values())
                    point_count += 1
                    sum_friction += worst_friction
                    min_friction = worst_friction if min_friction is None else min(min_friction, worst_friction)
                    max_friction = worst_friction if max_friction is None else max(max_friction, worst_friction)

            processed_steps += 1
            if progress_callback is not None:
                progress_callback(processed_steps, total_steps)

        if checkpoint_callback is not None and point_count > 0:
            checkpoint_summary = SpikeScanSummary(
                point_count=point_count,
                mean_friction_score=sum_friction / point_count,
                min_friction_score=float(min_friction),
                max_friction_score=float(max_friction),
                start=summary_start,
                end=chunk_end,
                step_seconds=step_seconds,
            )
            checkpoint_callback(
                CycleExplorerResult(
                    cycle_labels=cycle_labels,
                    points=points,
                    summary=checkpoint_summary,
                )
            )

        chunk_start = chunk_end + timedelta(seconds=step_seconds)

    if point_count == 0:
        return CycleExplorerResult(cycle_labels=cycle_labels, points=[], summary=None)

    summary = SpikeScanSummary(
        point_count=point_count,
        mean_friction_score=sum_friction / point_count,
        min_friction_score=float(min_friction),
        max_friction_score=float(max_friction),
        start=summary_start,
        end=end,
        step_seconds=step_seconds,
    )
    return CycleExplorerResult(
        cycle_labels=cycle_labels,
        points=points,
        summary=summary,
    )


def _discover_cycle_labels(instruments) -> list[str]:
    now = datetime.now(UTC)
    records = [
        MarketRecord(
            base=instrument.base,
            quote=instrument.quote,
            bid=1.1,
            ask=1.2,
            timestamp=now,
            source="synthetic",
        )
        for instrument in instruments
    ]
    graph = build_graph(records)
    cycles = find_triangle_cycles(graph)
    return [_format_cycle_label(cycle) for cycle in cycles]


def _compute_cycle_scores(records: list[MarketRecord]) -> dict[str, float]:
    graph = build_graph(records)
    cycles = find_triangle_cycles(graph)
    if not cycles:
        return {}

    return {
        _format_cycle_label(cycle): analyze_triangle_cycle(graph, cycle).score
        for cycle in cycles
    }


def _format_cycle_label(cycle: tuple[str, str, str]) -> str:
    a, b, c = cycle
    return f"{a} -> {b} -> {c} -> {a}"
