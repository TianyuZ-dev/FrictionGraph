# FrictionGraph Project Plan (Updated)

## Core Idea
Detect market friction using graph-based cycle analysis instead of pure arbitrage.

---

## Graph Model

- Node = Currency / Asset
- Edge = Exchange rate (with bid/ask)
- Weight transform:
    w = -log(rate)

---

## Key Insight

For a cycle:
cycle_gain = Π(rate_i)

After log transform:
cycle_weight = Σ(-log(rate_i))

If:
cycle_weight < 0 → gain > 1 → anomaly

---

## Core Algorithms

### 1. Bellman-Ford (Detection Engine)

Purpose:
- Detect negative cycles efficiently

Pros:
- Fast
- Mathematically aligned with arbitrage detection
- Good baseline

Cons:
- Does not enumerate all cycles
- Limited interpretability

---

### 2. Path Search / Cycle Enumeration (Core Engine)

Goal:
Find all cycles (length 3~N)

Steps:
1. Build directed graph
2. DFS/BFS from each node
3. Stop when:
   - return to start
   - max depth reached
   - repeated node (invalid)

For each cycle:
- compute log sum
- compute friction score
- rank

---

## Friction Score

Option 1:
    friction = abs(sum(log(rate)))

Option 2:
    friction = -sum(log(rate)) (focus on >1 cycles)

---

## Pipeline

Data Loader
    ↓
Graph Builder
    ↓
Bellman-Ford (detect anomalies)
    ↓
Path Search (enumerate cycles)
    ↓
Friction Scoring
    ↓
Event Detection (region/sector mapping)
    ↓
News correlation (future)

---

## Data Source

- Dukascopy (FX tick / bid-ask)
- Future:
    - Crypto (Binance)
    - Equities
    - Futures

---

## Folder Structure

src/
    data/
    graph/
        graph_builder.py
        bellman_ford.py
        path_search.py
        scoring.py
    pipeline/
    utils/

---

## Roadmap

### Phase 1
- FX only
- Bellman-Ford + simple triangle

### Phase 2
- Multi-length cycles
- Ranking system

### Phase 3
- Multi-asset graph
- Sector tagging

### Phase 4
- News integration (ANAS)

---

## Final Vision

Not arbitrage trading system.

A:
Market Friction Detection Engine
