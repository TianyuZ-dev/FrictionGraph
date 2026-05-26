from src.graph.cycle_result import CycleResult


def score_cycle(weights: list[float]) -> float:
    return sum(weights)

def analyze_triangle_cycle(
        graph: dict[str, dict[str, float]],
        cycle: tuple[str, str, str],
) -> CycleResult:
    a, b, c = cycle

    score = score_cycle([
        graph[a][b],
        graph[b][c],
        graph[c][a],
    ])

    return CycleResult(
        path=cycle,
        score=score,
    )