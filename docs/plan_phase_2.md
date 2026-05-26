# FrictionGraph Phase 2 Plan

## Goal

Build the next stage of FrictionGraph around historical event research and live friction monitoring.

Phase 2 focuses on:

- storing and querying raw tick data
- measuring friction around historical events
- using a single global baseline for first-pass noise control
- building a live monitor that keeps watching recent market data

---

## Core Research Direction

FrictionGraph is not trying to force all markets into perfectly aligned snapshots.

The key idea is:

- markets react asynchronously
- different currency chains update at different speeds
- those short-lived differences may contain meaningful geopolitical or macro friction

For any analysis time `t`, the system should use the latest known quote at or before `t` for each instrument.

This means raw tick data is the primary source of truth.

---

## Data Principle

Phase 2 will prioritize raw data.

- keep full raw tick history in SQL
- do not force minute-level alignment as the core data model
- use query-time reconstruction of latest-known market state
- later apply pooling and rolling analysis over time windows

---

## Baseline Strategy

For Phase 2, baseline will be global and unified.

Rationale:

- keep the first research pipeline simple
- reduce data engineering complexity
- create one common benchmark for alerting and historical comparison

Interpretation rule:

- if certain currency families naturally show higher friction more often, that is still informative
- Phase 2 will treat this as part of the global market noise distribution
- more detailed family-specific baselines can be added in a later version

Baseline usage:

- compare event-window friction against normal-period friction
- define a first-pass threshold for what counts as unusual
- support both historical interpretation and live alerting

---

## Historical Event Study

### First Main Event

Use the `US-China Tariff Shock` as the first major historical case.

Why this event:

- clear time anchors
- strong policy divergence between the U.S. and China
- likely asynchronous reactions across currency chains
- good data availability

### Event Window

Primary event window:

- `2025-04-02` to `2025-04-09`

Key dates inside the event:

- `2025-04-02`: broad U.S. tariff announcement
- `2025-04-04`: China retaliatory measures
- `2025-04-09` to `2025-04-11`: tariff pause/escalation regime shift

### Historical Questions

For this event, we want to study:

- whether friction rises meaningfully during the tariff shock
- which currency chains react earlier or later
- how long the friction persists
- whether the observed friction exceeds normal market noise

### Candidate Instruments

First-pass instrument set:

- `USD/CNH`
- `USD/JPY`
- `EUR/USD`
- `USD/CHF`
- `XAU/USD` or another global risk proxy

This list can be refined depending on Dukascopy coverage and data quality.

---

## Baseline Windows

Phase 2 will compare the event window with calm reference windows of similar length.

Initial baseline candidates:

- `2025-03-05` to `2025-03-12`
- `2025-03-19` to `2025-03-26`

These windows should be checked to avoid major overlapping macro shocks.

Baseline study goals:

- estimate normal friction distribution
- measure the noise floor
- support first threshold selection

---

## Historical Pipeline

### Step 1

Query and store raw historical tick data for the chosen instruments and windows.

### Step 2

For chosen analysis times inside the event window:

- query latest available ticks before time `t`
- reconstruct the latest-known market state
- build graph edges from those quotes

### Step 3

Calculate friction measures over time:

- cycle scores
- negative cycles
- pooled friction over short rolling windows

### Future Model Extensions

Phase 2 will keep the current `latest-known-state` replay model as the working baseline.

Two important future extensions should remain on the roadmap:

1. Time-ordered path model

- a future version may require path legs to follow temporal order along the chain
- this is more relevant for execution-style modeling than for the current friction-discovery stage
- for now, this is explicitly deferred

2. Window-max replay model

- instead of taking one single replay state every `N` seconds or minutes
- a future version may scan all replay states inside a short window such as `5 minutes`
- then keep the strongest friction value inside that window
- this is important because meaningful friction spikes may be brief and otherwise missed by coarse sampling

Current decision:

- keep the replay model simple
- reduce `step_seconds` to a smaller cadence
- use finer replay sampling first
- revisit window-max replay after validating that higher time resolution reveals more structure

### Step 4

Compare event-window friction against global baseline windows.

### Step 5

Prepare visual outputs for GitHub demos:

- friction-over-time charts
- highlighted anomaly windows
- event vs baseline comparison views

---

## Live Monitor

The live system should run continuously and monitor recent market state.

### Main Purpose

- keep ingesting recent raw market ticks
- watch a rolling recent window such as `24h` or `48h`
- detect whether friction rises above the global baseline threshold
- visually warn when the system enters an alert state

### Live Monitor Responsibilities

- query live or near-live market data
- store only the recent monitoring horizon
- reconstruct latest-known graph state repeatedly
- compute friction signals continuously
- trigger warning state when friction becomes unusual

### Alert Behavior

When friction exceeds the baseline threshold:

- the HTML visualization should visibly change
- the system should mark the alert time
- the relevant instruments and cycles should be recorded

### Evidence Preservation

If a meaningful alert occurs, save:

- alert timestamp
- instruments involved
- cycle path
- friction score
- recent window around the alert

This will help validate the idea when real interesting events occur.

---

## Phase 2 Engineering Priorities

1. Strengthen raw historical data ingestion.
2. Build reliable SQL query functions for time ranges and latest-known quotes.
3. Run the first historical event study on the tariff shock.
4. Run the same logic on calm baseline windows.
5. Define a first global friction threshold.
6. Build a live rolling monitor and alert-oriented visualization.

---

## Phase 2 Success Criteria

Phase 2 is successful if FrictionGraph can:

- ingest raw historical tick data for selected instruments
- reconstruct latest-known graph states at analysis times
- show higher friction during major event windows than during calm windows
- generate a usable first global baseline threshold
- run a live monitor that changes state when friction becomes unusual
