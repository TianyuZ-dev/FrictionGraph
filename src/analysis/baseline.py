from dataclasses import dataclass
from datetime import datetime, timedelta
from random import Random
from statistics import mean

import sqlite3

from src.db.repository import get_latest_ticks_before_time
from src.graph.graph_builder import build_graph
from src.graph.path_search import find_triangle_cycles
from src.graph.scoring import analyze_triangle_cycle


@dataclass
class BaselineWindow:
    name: str
    start: datetime
    end: datetime


@dataclass
class BaselineSample:
    window_name: str
    analysis_time: datetime
    friction_score: float
    raw_min_score: float
    raw_max_score: float
    num_cycles: int


@dataclass
class BaselineSummary:
    sample_count: int
    mean_friction_score: float
    min_friction_score: float
    max_friction_score: float
    p05_friction_score: float
    p50_friction_score: float
    p95_friction_score: float


def generate_random_analysis_times(
    windows: list[BaselineWindow],
    samples_per_window: int,
    seed: int = 42,
) -> list[tuple[str, datetime]]:
    rng = Random(seed)
    analysis_times: list[tuple[str, datetime]] = []

    for window in windows:
        span_seconds = int((window.end - window.start).total_seconds())

        for _ in range(samples_per_window):
            offset_seconds = rng.randint(0, span_seconds)
            analysis_time = window.start + timedelta(seconds=offset_seconds)
            analysis_times.append((window.name, analysis_time))

    return analysis_times


def compute_baseline_samples(
    connection: sqlite3.Connection,
    instruments: list[str],
    windows: list[BaselineWindow],
    samples_per_window: int = 100,
    seed: int = 42,
) -> list[BaselineSample]:
    samples: list[BaselineSample] = []
    analysis_times = generate_random_analysis_times(
        windows=windows,
        samples_per_window=samples_per_window,
        seed=seed,
    )

    for window_name, analysis_time in analysis_times:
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

        scores = [analyze_triangle_cycle(graph, cycle).score for cycle in cycles]
        friction_score = min(-abs(score) for score in scores)

        samples.append(
            BaselineSample(
                window_name=window_name,
                analysis_time=analysis_time,
                friction_score=friction_score,
                raw_min_score=min(scores),
                raw_max_score=max(scores),
                num_cycles=len(scores),
            )
        )

    return samples


def summarize_baseline_samples(
    samples: list[BaselineSample],
) -> BaselineSummary | None:
    if not samples:
        return None

    friction_scores = sorted(sample.friction_score for sample in samples)

    return BaselineSummary(
        sample_count=len(samples),
        mean_friction_score=mean(friction_scores),
        min_friction_score=min(friction_scores),
        max_friction_score=max(friction_scores),
        p05_friction_score=_percentile(friction_scores, 0.05),
        p50_friction_score=_percentile(friction_scores, 0.50),
        p95_friction_score=_percentile(friction_scores, 0.95),
    )


def _percentile(values: list[float], p: float) -> float:
    if not values:
        raise ValueError("values must not be empty")

    if len(values) == 1:
        return values[0]

    index = (len(values) - 1) * p
    lower_index = int(index)
    upper_index = min(lower_index + 1, len(values) - 1)
    fraction = index - lower_index

    lower = values[lower_index]
    upper = values[upper_index]

    return lower + (upper - lower) * fraction
