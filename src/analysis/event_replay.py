from dataclasses import dataclass
from datetime import datetime, timedelta
from statistics import mean

import sqlite3

from src.db.repository import get_latest_ticks_before_time
from src.graph.graph_builder import build_graph
from src.graph.path_search import find_triangle_cycles
from src.graph.scoring import analyze_triangle_cycle


@dataclass
class EventReplayPoint:
    analysis_time: datetime
    friction_score: float
    raw_min_score: float
    raw_max_score: float
    num_cycles: int
    winning_cycle_path: str
    winning_cycle_raw_score: float
    leg_details: list[dict[str, str | float]]


@dataclass
class EventReplaySummary:
    point_count: int
    mean_friction_score: float
    min_friction_score: float
    max_friction_score: float


def generate_replay_times(
    anchor: datetime,
    pre_hours: int,
    post_hours: int,
    step_seconds: int,
) -> list[datetime]:
    start = anchor - timedelta(hours=pre_hours)
    end = anchor + timedelta(hours=post_hours)

    times: list[datetime] = []
    current = start

    while current <= end:
        times.append(current)
        current += timedelta(seconds=step_seconds)

    return times


def compute_event_replay_points(
    connection: sqlite3.Connection,
    instruments: list[str],
    anchor: datetime,
    pre_hours: int,
    post_hours: int,
    step_seconds: int,
) -> list[EventReplayPoint]:
    points: list[EventReplayPoint] = []

    for analysis_time in generate_replay_times(
        anchor=anchor,
        pre_hours=pre_hours,
        post_hours=post_hours,
        step_seconds=step_seconds,
    ):
        records = get_latest_ticks_before_time(
            connection=connection,
            instruments=instruments,
            analysis_time=analysis_time,
        )

        if len(records) < 3:
            continue

        graph = build_graph(records)
        cycles = find_triangle_cycles(graph)

        if not cycles:
            continue

        edge_metadata = _build_edge_metadata(records)
        scores = [analyze_triangle_cycle(graph, cycle).score for cycle in cycles]
        winning_cycle, winning_score = max(
            ((cycle, analyze_triangle_cycle(graph, cycle).score) for cycle in cycles),
            key=lambda item: abs(item[1]),
        )
        friction_score = -abs(winning_score)

        points.append(
            EventReplayPoint(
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
        )

    return points


def summarize_event_replay_points(
    points: list[EventReplayPoint],
) -> EventReplaySummary | None:
    if not points:
        return None

    friction_scores = [point.friction_score for point in points]

    return EventReplaySummary(
        point_count=len(points),
        mean_friction_score=mean(friction_scores),
        min_friction_score=min(friction_scores),
        max_friction_score=max(friction_scores),
    )


def _format_cycle_path(cycle: tuple[str, str, str]) -> str:
    a, b, c = cycle
    return f"{a} -> {b} -> {c} -> {a}"


def _build_edge_metadata(records) -> dict[tuple[str, str], dict[str, str | datetime]]:
    metadata: dict[tuple[str, str], dict[str, str | datetime]] = {}

    for record in records:
        instrument_name = f"{record.base}/{record.quote}"

        metadata[(record.base, record.quote)] = {
            "source_instrument": instrument_name,
            "timestamp": record.timestamp,
            "direction": "direct",
        }
        metadata[(record.quote, record.base)] = {
            "source_instrument": instrument_name,
            "timestamp": record.timestamp,
            "direction": "reverse",
        }

    return metadata


def _build_leg_details(
    cycle: tuple[str, str, str],
    edge_metadata: dict[tuple[str, str], dict[str, str | datetime]],
    analysis_time: datetime,
) -> list[dict[str, str | float]]:
    a, b, c = cycle
    legs = [(a, b), (b, c), (c, a)]
    details: list[dict[str, str | float]] = []

    for from_currency, to_currency in legs:
        metadata = edge_metadata[(from_currency, to_currency)]
        timestamp = metadata["timestamp"]
        assert isinstance(timestamp, datetime)
        age_seconds = max((analysis_time - timestamp).total_seconds(), 0.0)

        details.append(
            {
                "edge": f"{from_currency}->{to_currency}",
                "source_instrument": str(metadata["source_instrument"]),
                "timestamp": timestamp.isoformat(),
                "direction": str(metadata["direction"]),
                "age_seconds": age_seconds,
            }
        )

    return details
