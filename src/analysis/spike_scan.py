from dataclasses import dataclass
from datetime import datetime, timedelta
from heapq import heappush, heappushpop
from statistics import mean

import duckdb
import pandas as pd

from src.analysis.event_replay import (
    EventReplayPoint,
    _build_edge_metadata,
    _build_leg_details,
    _format_cycle_path,
)
from src.data.market_record import MarketRecord
from src.graph.graph_builder import build_graph
from src.graph.path_search import find_triangle_cycles
from src.graph.scoring import analyze_triangle_cycle


@dataclass
class TimelinePoint:
    analysis_time: datetime
    friction_score: float
    winning_cycle_path: str | None = None
    winning_cycle_raw_score: float | None = None
    num_cycles: int | None = None


@dataclass
class SpikeScanSummary:
    point_count: int
    mean_friction_score: float
    min_friction_score: float
    max_friction_score: float
    start: datetime
    end: datetime
    step_seconds: int


@dataclass
class ExplorerScanResult:
    timeline_points: list[TimelinePoint]
    top_points: list[EventReplayPoint]
    summary: SpikeScanSummary | None


def scan_top_spikes_duckdb(
    connection: duckdb.DuckDBPyConnection,
    instruments: list[str],
    start: datetime,
    end: datetime,
    step_seconds: int,
    chunk_hours: int,
    top_k: int,
    progress_callback=None,
) -> tuple[list[EventReplayPoint], SpikeScanSummary | None]:
    instrument_keys = [_normalize_instrument_name(name) for name in instruments]
    total_steps = int(((end - start).total_seconds() // step_seconds) + 1)
    processed_steps = 0

    top_heap: list[tuple[float, int, EventReplayPoint]] = []
    sum_friction = 0.0
    min_friction = None
    max_friction = None
    point_count = 0
    sequence = 0

    chunk_start = start
    chunk_delta = timedelta(hours=chunk_hours)

    while chunk_start <= end:
        chunk_end = min(chunk_start + chunk_delta, end)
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
                point = _compute_point_from_records(
                    analysis_time=analysis_time,
                    records=records,
                )

                if point is not None:
                    point_count += 1
                    sum_friction += point.friction_score
                    min_friction = (
                        point.friction_score
                        if min_friction is None
                        else min(min_friction, point.friction_score)
                    )
                    max_friction = (
                        point.friction_score
                        if max_friction is None
                        else max(max_friction, point.friction_score)
                    )

                    heap_item = (-point.friction_score, sequence, point)
                    if len(top_heap) < top_k:
                        heappush(top_heap, heap_item)
                    else:
                        if heap_item > top_heap[0]:
                            heappushpop(top_heap, heap_item)
                    sequence += 1

            processed_steps += 1
            if progress_callback is not None:
                progress_callback(processed_steps, total_steps)

        chunk_start = chunk_end + timedelta(seconds=step_seconds)

    if point_count == 0:
        return [], None

    top_points = [
        item[2]
        for item in sorted(
            top_heap,
            key=lambda item: item[2].friction_score,
        )
    ]

    summary = SpikeScanSummary(
        point_count=point_count,
        mean_friction_score=sum_friction / point_count,
        min_friction_score=float(min_friction),
        max_friction_score=float(max_friction),
        start=start,
        end=end,
        step_seconds=step_seconds,
    )

    return top_points, summary


def scan_explorer_dataset_duckdb(
    connection: duckdb.DuckDBPyConnection,
    instruments: list[str],
    start: datetime,
    end: datetime,
    step_seconds: int,
    chunk_hours: int,
    top_k: int,
    progress_callback=None,
) -> ExplorerScanResult:
    instrument_keys = [_normalize_instrument_name(name) for name in instruments]
    total_steps = int(((end - start).total_seconds() // step_seconds) + 1)
    processed_steps = 0

    timeline_points: list[TimelinePoint] = []
    top_heap: list[tuple[float, int, EventReplayPoint]] = []
    sum_friction = 0.0
    min_friction = None
    max_friction = None
    point_count = 0
    sequence = 0

    chunk_start = start
    chunk_delta = timedelta(hours=chunk_hours)

    while chunk_start <= end:
        chunk_end = min(chunk_start + chunk_delta, end)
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
                point = _compute_point_from_records(
                    analysis_time=analysis_time,
                    records=records,
                )

                if point is not None:
                    point_count += 1
                    sum_friction += point.friction_score
                    min_friction = (
                        point.friction_score
                        if min_friction is None
                        else min(min_friction, point.friction_score)
                    )
                    max_friction = (
                        point.friction_score
                        if max_friction is None
                        else max(max_friction, point.friction_score)
                    )
                    timeline_points.append(
                        TimelinePoint(
                            analysis_time=analysis_time,
                            friction_score=point.friction_score,
                            winning_cycle_path=point.winning_cycle_path,
                            winning_cycle_raw_score=point.winning_cycle_raw_score,
                            num_cycles=point.num_cycles,
                        )
                    )

                    heap_item = (-point.friction_score, sequence, point)
                    if len(top_heap) < top_k:
                        heappush(top_heap, heap_item)
                    else:
                        if heap_item > top_heap[0]:
                            heappushpop(top_heap, heap_item)
                    sequence += 1

            processed_steps += 1
            if progress_callback is not None:
                progress_callback(processed_steps, total_steps)

        chunk_start = chunk_end + timedelta(seconds=step_seconds)

    if point_count == 0:
        return ExplorerScanResult(
            timeline_points=[],
            top_points=[],
            summary=None,
        )

    top_points = [
        item[2]
        for item in sorted(
            top_heap,
            key=lambda item: item[2].friction_score,
        )
    ]

    summary = SpikeScanSummary(
        point_count=point_count,
        mean_friction_score=sum_friction / point_count,
        min_friction_score=float(min_friction),
        max_friction_score=float(max_friction),
        start=start,
        end=end,
        step_seconds=step_seconds,
    )

    return ExplorerScanResult(
        timeline_points=timeline_points,
        top_points=top_points,
        summary=summary,
    )


def _generate_times_for_range(
    start: datetime,
    end: datetime,
    step_seconds: int,
) -> list[datetime]:
    times: list[datetime] = []
    current = start

    while current <= end:
        times.append(current)
        current += timedelta(seconds=step_seconds)

    return times


def _fetch_latest_records_for_times(
    connection: duckdb.DuckDBPyConnection,
    instrument_keys: list[str],
    analysis_times: list[datetime],
) -> dict[datetime, list[MarketRecord]]:
    times_frame = pd.DataFrame(
        {
            "analysis_time": pd.to_datetime(
                [time.isoformat() for time in analysis_times],
                utc=True,
            )
        }
    )
    connection.register("analysis_times_df", times_frame)

    records_by_time: dict[datetime, list[MarketRecord]] = {
        time: [] for time in analysis_times
    }

    for instrument_key in instrument_keys:
        rows = connection.execute(
            """
            SELECT
                CAST(a.analysis_time AS VARCHAR) AS analysis_time,
                CAST(t.timestamp_utc AS VARCHAR) AS tick_time,
                t.base,
                t.quote,
                t.bidPrice,
                t.askPrice
            FROM analysis_times_df a
            ASOF LEFT JOIN (
                SELECT
                    timestamp_utc,
                    base,
                    quote,
                    bidPrice,
                    askPrice
                FROM fx_ticks
                WHERE instrument = ?
                ORDER BY timestamp_utc
            ) t
            ON a.analysis_time >= t.timestamp_utc
            ORDER BY a.analysis_time
            """,
            [instrument_key],
        ).fetchall()

        for analysis_time_text, tick_time_text, base, quote, bid, ask in rows:
            if tick_time_text is None:
                continue

            analysis_time = datetime.fromisoformat(str(analysis_time_text))
            tick_time = datetime.fromisoformat(str(tick_time_text))

            records_by_time[analysis_time].append(
                MarketRecord(
                    base=str(base),
                    quote=str(quote),
                    bid=float(bid),
                    ask=float(ask),
                    timestamp=tick_time,
                    source="duckdb_parquet",
                )
            )

    connection.unregister("analysis_times_df")
    return records_by_time


def _compute_point_from_records(
    analysis_time: datetime,
    records: list[MarketRecord],
) -> EventReplayPoint | None:
    graph = build_graph(records)
    cycles = find_triangle_cycles(graph)

    if not cycles:
        return None

    edge_metadata = _build_edge_metadata(records)
    cycle_results = [
        (cycle, analyze_triangle_cycle(graph, cycle).score)
        for cycle in cycles
    ]
    scores = [score for _, score in cycle_results]
    winning_cycle, winning_score = max(
        cycle_results,
        key=lambda item: abs(item[1]),
    )
    friction_score = -abs(winning_score)

    return EventReplayPoint(
        analysis_time=analysis_time,
        friction_score=friction_score,
        raw_min_score=min(scores),
        raw_max_score=max(scores),
        num_cycles=len(scores),
        winning_cycle_path=_format_cycle_path(winning_cycle),
        winning_cycle_raw_score=winning_score,
        leg_details=_build_leg_details(
            cycle=winning_cycle,
            edge_metadata=edge_metadata,
            analysis_time=analysis_time,
        ),
    )


def _normalize_instrument_name(name: str) -> str:
    return name.replace("/", "_")
