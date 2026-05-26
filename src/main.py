from src.data.dukascopy_loader import (
    build_market_records_from_batches,
    load_dukascopy_fx_ticks,
)
from src.db.database import get_connection, initialize_database
from src.db.repository import (
    count_fx_ticks,
    count_fx_ticks_by_instrument,
    insert_fx_ticks,
)
from src.graph.cycle_result import CycleResult
from src.graph.graph_builder import build_graph
from src.graph.path_search import find_triangle_cycles
from src.graph.scoring import analyze_triangle_cycle


def main() -> None:
    initialize_database()

    batches = load_dukascopy_fx_ticks()

    connection = get_connection()

    for batch in batches:
        insert_fx_ticks(
            connection=connection,
            df=batch.ticks,
            source="dukascopy",
            instrument=batch.instrument,
            base=batch.base,
            quote=batch.quote,
        )

    print(f"Total fx_ticks rows: {count_fx_ticks(connection)}")

    for instrument, count in count_fx_ticks_by_instrument(connection):
        print(f"{instrument}: {count}")

    connection.close()

    records = build_market_records_from_batches(batches)
    graph = build_graph(records)
    cycles = find_triangle_cycles(graph)

    results: list[CycleResult] = []

    for cycle in cycles:
        result = analyze_triangle_cycle(graph, cycle)

        if result.is_anomaly:
            results.append(result)

    results.sort(key=lambda result: result.score)

    print("Negative triangle cycles:")

    for result in results:
        a, b, c = result.path
        print(f"{a} -> {b} -> {c} -> {a}: {result.score:.6f}")


if __name__ == "__main__":
    main()
