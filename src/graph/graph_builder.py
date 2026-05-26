import math
from src.data.market_record import MarketRecord

def build_graph(records: list[MarketRecord]) -> dict[str, dict[str,float]]:
    graph: dict[str, dict[str,float]] = {}

    for record in records:

        if record.base not in graph:
            graph[record.base] = {}
        
        if record.quote not in graph:
            graph[record.quote] = {}

        graph[record.base][record.quote] = -math.log(record.bid)
        graph[record.quote][record.base] = -math.log(1 / record.ask)

    return graph
