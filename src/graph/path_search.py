def find_triangle_cycles(
        graph: dict[str, dict[str, float]]
) -> list[tuple[str, str, str]]:
    cycles: list[tuple[str, str, str]] = []
    seen: set[tuple[str, str, str]] = set()

    for a in graph:
        for b in graph[a]:
            if b == a:
                continue

            for c in graph[b]:
                if c == a or c == b:
                    continue

                if a in graph[c]:
                    cycle = (a, b, c)
                    normalized = min(
                        (a, b, c),
                        (b, c, a),
                        (c, a, b), 
                    )

                    if normalized not in seen:
                        seen.add(normalized)
                        cycles.append(cycle)
    
    return cycles

