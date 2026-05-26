import csv
import json
from pathlib import Path

from src.analysis.baseline import BaselineSample, BaselineSummary
from src.analysis.event_replay import EventReplayPoint, EventReplaySummary
from src.analysis.spike_scan import SpikeScanSummary


def write_baseline_report(
    samples: list[BaselineSample],
    summary: BaselineSummary,
    output_path: Path,
) -> None:
    output_path.parent.mkdir(parents=True, exist_ok=True)

    payload = {
        "summary": {
            "sample_count": summary.sample_count,
            "mean_friction_score": summary.mean_friction_score,
            "min_friction_score": summary.min_friction_score,
            "max_friction_score": summary.max_friction_score,
            "p05_friction_score": summary.p05_friction_score,
            "p50_friction_score": summary.p50_friction_score,
            "p95_friction_score": summary.p95_friction_score,
        },
        "samples": [
            {
                "window_name": sample.window_name,
                "analysis_time": sample.analysis_time.isoformat(),
                "friction_score": sample.friction_score,
                "raw_min_score": sample.raw_min_score,
                "raw_max_score": sample.raw_max_score,
                "num_cycles": sample.num_cycles,
            }
            for sample in samples
        ],
    }

    html = f"""<!DOCTYPE html>
<html lang="en">
<head>
  <meta charset="UTF-8">
  <meta name="viewport" content="width=device-width, initial-scale=1.0">
  <title>FrictionGraph Baseline Report</title>
  <style>
    :root {{
      --bg: #f3efe7;
      --panel: #fffdf8;
      --ink: #1d2a2f;
      --muted: #5a6a70;
      --accent: #0f766e;
      --alert: #b91c1c;
      --line: #d7d1c7;
    }}
    * {{ box-sizing: border-box; }}
    body {{
      margin: 0;
      font-family: Georgia, "Times New Roman", serif;
      background:
        radial-gradient(circle at top left, #fdf7eb 0, #f3efe7 40%, #ece7dc 100%);
      color: var(--ink);
    }}
    .wrap {{
      max-width: 1200px;
      margin: 0 auto;
      padding: 32px 20px 48px;
    }}
    h1 {{
      margin: 0 0 8px;
      font-size: 42px;
      line-height: 1.05;
    }}
    .sub {{
      margin: 0 0 24px;
      color: var(--muted);
      font-size: 18px;
    }}
    .grid {{
      display: grid;
      grid-template-columns: repeat(auto-fit, minmax(180px, 1fr));
      gap: 14px;
      margin-bottom: 24px;
    }}
    .card {{
      background: var(--panel);
      border: 1px solid var(--line);
      border-radius: 18px;
      padding: 16px;
      box-shadow: 0 8px 20px rgba(39, 32, 24, 0.05);
    }}
    .label {{
      color: var(--muted);
      font-size: 13px;
      text-transform: uppercase;
      letter-spacing: 0.08em;
    }}
    .value {{
      margin-top: 8px;
      font-size: 28px;
      font-weight: 700;
    }}
    .panel {{
      background: var(--panel);
      border: 1px solid var(--line);
      border-radius: 24px;
      padding: 20px;
      margin-bottom: 22px;
      box-shadow: 0 10px 24px rgba(39, 32, 24, 0.06);
    }}
    .panel h2 {{
      margin: 0 0 12px;
      font-size: 24px;
    }}
    svg {{
      width: 100%;
      height: auto;
      display: block;
    }}
    .axis {{
      stroke: #8f8a80;
      stroke-width: 1;
    }}
    .zero-line {{
      stroke: var(--alert);
      stroke-width: 1.5;
      stroke-dasharray: 6 4;
    }}
    .scatter-point {{
      fill: var(--accent);
      opacity: 0.7;
    }}
    .hist-bar {{
      fill: #1f8a70;
      opacity: 0.82;
    }}
    table {{
      width: 100%;
      border-collapse: collapse;
      font-size: 14px;
    }}
    th, td {{
      text-align: left;
      padding: 10px 8px;
      border-bottom: 1px solid var(--line);
    }}
    th {{
      color: var(--muted);
      font-weight: 600;
      text-transform: uppercase;
      font-size: 12px;
      letter-spacing: 0.08em;
    }}
    .note {{
      color: var(--muted);
      font-size: 14px;
      margin-top: 10px;
    }}
  </style>
</head>
<body>
  <div class="wrap">
    <h1>FrictionGraph Baseline</h1>
    <p class="sub">Global calm-period friction distribution using latest-known tradeable quotes, mapped to scores that are always 0 or negative.</p>

    <div class="grid">
      <div class="card"><div class="label">Samples</div><div class="value" id="sampleCount"></div></div>
      <div class="card"><div class="label">Mean Friction</div><div class="value" id="meanFriction"></div></div>
      <div class="card"><div class="label">P05</div><div class="value" id="p05"></div></div>
      <div class="card"><div class="label">Median</div><div class="value" id="p50"></div></div>
      <div class="card"><div class="label">P95</div><div class="value" id="p95"></div></div>
      <div class="card"><div class="label">Min Friction</div><div class="value" id="minFriction"></div></div>
    </div>

    <div class="panel">
      <h2>Friction Score Scatter</h2>
      <svg id="scatter" viewBox="0 0 1000 320" preserveAspectRatio="none"></svg>
      <div class="note">Each point is one randomly sampled analysis time from a calm baseline window.</div>
    </div>

    <div class="panel">
      <h2>Friction Score Histogram</h2>
      <svg id="histogram" viewBox="0 0 1000 320" preserveAspectRatio="none"></svg>
      <div class="note">This shows how often baseline friction falls into each score bucket.</div>
    </div>

    <div class="panel">
      <h2>First 20 Samples</h2>
      <table>
        <thead>
          <tr>
            <th>Window</th>
            <th>Analysis Time</th>
            <th>Friction Score</th>
            <th>Raw Min Score</th>
            <th>Raw Max Score</th>
            <th>Total Cycles</th>
          </tr>
        </thead>
        <tbody id="sampleTable"></tbody>
      </table>
    </div>
  </div>

  <script id="baseline-data" type="application/json">{json.dumps(payload)}</script>
  <script>
    const data = JSON.parse(document.getElementById("baseline-data").textContent);
    const summary = data.summary;
    const samples = data.samples;

    const fmt = (value, digits = 6) => Number(value).toFixed(digits);
    document.getElementById("sampleCount").textContent = summary.sample_count;
    document.getElementById("meanFriction").textContent = fmt(summary.mean_friction_score);
    document.getElementById("p05").textContent = fmt(summary.p05_friction_score);
    document.getElementById("p50").textContent = fmt(summary.p50_friction_score);
    document.getElementById("p95").textContent = fmt(summary.p95_friction_score);
    document.getElementById("minFriction").textContent = fmt(summary.min_friction_score);

    function drawScatter() {{
      const svg = document.getElementById("scatter");
      const width = 1000;
      const height = 320;
      const pad = {{ left: 60, right: 20, top: 20, bottom: 40 }};
      const innerW = width - pad.left - pad.right;
      const innerH = height - pad.top - pad.bottom;
      const scores = samples.map(sample => sample.friction_score);
      const minY = Math.min(...scores);
      const maxY = Math.max(...scores);
      const ySpan = maxY - minY || 1;
      const zeroY = pad.top + (maxY / ySpan) * innerH;

      let markup = `
        <line class="axis" x1="${{pad.left}}" y1="${{height - pad.bottom}}" x2="${{width - pad.right}}" y2="${{height - pad.bottom}}"></line>
        <line class="axis" x1="${{pad.left}}" y1="${{pad.top}}" x2="${{pad.left}}" y2="${{height - pad.bottom}}"></line>
        <line class="zero-line" x1="${{pad.left}}" y1="${{zeroY}}" x2="${{width - pad.right}}" y2="${{zeroY}}"></line>
      `;

      samples.forEach((sample, index) => {{
        const x = pad.left + (index / Math.max(samples.length - 1, 1)) * innerW;
        const y = pad.top + ((maxY - sample.friction_score) / ySpan) * innerH;
        markup += `<circle class="scatter-point" cx="${{x}}" cy="${{y}}" r="4"></circle>`;
      }});

      markup += `
        <text x="${{pad.left}}" y="${{pad.top - 4}}" font-size="12" fill="#5a6a70">max: ${{fmt(maxY)}}</text>
        <text x="${{pad.left}}" y="${{height - pad.bottom + 18}}" font-size="12" fill="#5a6a70">samples</text>
        <text x="${{pad.left}}" y="${{height - pad.bottom - 6}}" font-size="12" fill="#b91c1c">zero line</text>
        <text x="${{pad.left}}" y="${{height - 8}}" font-size="12" fill="#5a6a70">min: ${{fmt(minY)}}</text>
      `;

      svg.innerHTML = markup;
    }}

    function drawHistogram() {{
      const svg = document.getElementById("histogram");
      const width = 1000;
      const height = 320;
      const pad = {{ left: 60, right: 20, top: 20, bottom: 40 }};
      const innerW = width - pad.left - pad.right;
      const innerH = height - pad.top - pad.bottom;
      const values = samples.map(sample => sample.friction_score);
      const min = Math.min(...values);
      const max = Math.max(...values);
      const bins = 16;
      const span = max - min || 1;
      const bucketSize = span / bins;
      const counts = Array.from({{ length: bins }}, () => 0);

      values.forEach(value => {{
        let index = Math.floor((value - min) / bucketSize);
        if (index >= bins) index = bins - 1;
        counts[index] += 1;
      }});

      const maxCount = Math.max(...counts, 1);
      const barW = innerW / bins;

      let markup = `
        <line class="axis" x1="${{pad.left}}" y1="${{height - pad.bottom}}" x2="${{width - pad.right}}" y2="${{height - pad.bottom}}"></line>
        <line class="axis" x1="${{pad.left}}" y1="${{pad.top}}" x2="${{pad.left}}" y2="${{height - pad.bottom}}"></line>
      `;

      counts.forEach((count, index) => {{
        const x = pad.left + index * barW + 2;
        const barHeight = (count / maxCount) * innerH;
        const y = height - pad.bottom - barHeight;
        markup += `<rect class="hist-bar" x="${{x}}" y="${{y}}" width="${{Math.max(barW - 4, 1)}}" height="${{barHeight}}"></rect>`;
      }});

      markup += `
        <text x="${{pad.left}}" y="${{pad.top - 4}}" font-size="12" fill="#5a6a70">count max: ${{maxCount}}</text>
        <text x="${{pad.left}}" y="${{height - 8}}" font-size="12" fill="#5a6a70">score range: ${{fmt(min)}} to ${{fmt(max)}}</text>
      `;

      svg.innerHTML = markup;
    }}

    function fillTable() {{
      const tbody = document.getElementById("sampleTable");
      tbody.innerHTML = samples.slice(0, 20).map(sample => `
        <tr>
          <td>${{sample.window_name}}</td>
          <td>${{sample.analysis_time}}</td>
          <td>${{fmt(sample.friction_score)}}</td>
          <td>${{fmt(sample.raw_min_score)}}</td>
          <td>${{fmt(sample.raw_max_score)}}</td>
          <td>${{sample.num_cycles}}</td>
        </tr>
      `).join("");
    }}

    drawScatter();
    drawHistogram();
    fillTable();
  </script>
</body>
</html>
"""

    output_path.write_text(html, encoding="utf-8")


def write_event_comparison_report(
    baseline_samples: list[BaselineSample],
    baseline_summary: BaselineSummary,
    event_samples: list[BaselineSample],
    event_summary: BaselineSummary,
    event_name: str,
    output_path: Path,
) -> None:
    output_path.parent.mkdir(parents=True, exist_ok=True)

    payload = {
        "baseline": {
            "summary": {
                "sample_count": baseline_summary.sample_count,
                "mean_friction_score": baseline_summary.mean_friction_score,
                "min_friction_score": baseline_summary.min_friction_score,
                "max_friction_score": baseline_summary.max_friction_score,
                "p05_friction_score": baseline_summary.p05_friction_score,
                "p50_friction_score": baseline_summary.p50_friction_score,
                "p95_friction_score": baseline_summary.p95_friction_score,
            },
            "samples": [
                {
                    "window_name": sample.window_name,
                    "analysis_time": sample.analysis_time.isoformat(),
                    "friction_score": sample.friction_score,
                    "raw_min_score": sample.raw_min_score,
                    "raw_max_score": sample.raw_max_score,
                    "num_cycles": sample.num_cycles,
                }
                for sample in baseline_samples
            ],
        },
        "event": {
            "name": event_name,
            "summary": {
                "sample_count": event_summary.sample_count,
                "mean_friction_score": event_summary.mean_friction_score,
                "min_friction_score": event_summary.min_friction_score,
                "max_friction_score": event_summary.max_friction_score,
                "p05_friction_score": event_summary.p05_friction_score,
                "p50_friction_score": event_summary.p50_friction_score,
                "p95_friction_score": event_summary.p95_friction_score,
            },
            "samples": [
                {
                    "window_name": sample.window_name,
                    "analysis_time": sample.analysis_time.isoformat(),
                    "friction_score": sample.friction_score,
                    "raw_min_score": sample.raw_min_score,
                    "raw_max_score": sample.raw_max_score,
                    "num_cycles": sample.num_cycles,
                }
                for sample in event_samples
            ],
        },
    }

    html = f"""<!DOCTYPE html>
<html lang="en">
<head>
  <meta charset="UTF-8">
  <meta name="viewport" content="width=device-width, initial-scale=1.0">
  <title>FrictionGraph Event Comparison</title>
  <style>
    :root {{
      --bg: #f5efe5;
      --panel: #fffdf8;
      --ink: #162025;
      --muted: #5c6a70;
      --baseline: #0f766e;
      --event: #b45309;
      --danger: #b91c1c;
      --line: #d9d0c3;
    }}
    * {{ box-sizing: border-box; }}
    body {{
      margin: 0;
      font-family: Georgia, "Times New Roman", serif;
      color: var(--ink);
      background:
        radial-gradient(circle at top right, #fdf8ef 0, #f5efe5 45%, #ece4d8 100%);
    }}
    .wrap {{
      max-width: 1280px;
      margin: 0 auto;
      padding: 32px 20px 56px;
    }}
    h1 {{
      margin: 0 0 6px;
      font-size: 42px;
      line-height: 1.05;
    }}
    .sub {{
      margin: 0 0 26px;
      color: var(--muted);
      font-size: 18px;
    }}
    .grid {{
      display: grid;
      grid-template-columns: repeat(auto-fit, minmax(200px, 1fr));
      gap: 14px;
      margin-bottom: 24px;
    }}
    .card {{
      background: var(--panel);
      border: 1px solid var(--line);
      border-radius: 18px;
      padding: 16px;
      box-shadow: 0 8px 22px rgba(37, 29, 22, 0.06);
    }}
    .label {{
      color: var(--muted);
      font-size: 12px;
      letter-spacing: 0.08em;
      text-transform: uppercase;
    }}
    .value {{
      margin-top: 8px;
      font-size: 28px;
      font-weight: 700;
    }}
    .panel {{
      background: var(--panel);
      border: 1px solid var(--line);
      border-radius: 24px;
      padding: 20px;
      margin-bottom: 24px;
      box-shadow: 0 10px 24px rgba(37, 29, 22, 0.06);
    }}
    .panel h2 {{
      margin: 0 0 10px;
      font-size: 24px;
    }}
    .legend {{
      display: flex;
      gap: 18px;
      margin-bottom: 10px;
      color: var(--muted);
      font-size: 14px;
    }}
    .swatch {{
      display: inline-block;
      width: 12px;
      height: 12px;
      border-radius: 999px;
      margin-right: 6px;
    }}
    .baseline {{ background: var(--baseline); }}
    .event {{ background: var(--event); }}
    svg {{
      width: 100%;
      height: auto;
      display: block;
    }}
    .axis {{
      stroke: #8f877b;
      stroke-width: 1;
    }}
    .zero-line {{
      stroke: var(--danger);
      stroke-width: 1.5;
      stroke-dasharray: 6 4;
    }}
    .baseline-point {{
      fill: var(--baseline);
      opacity: 0.62;
    }}
    .event-point {{
      fill: var(--event);
      opacity: 0.75;
    }}
    .baseline-bar {{
      fill: var(--baseline);
      opacity: 0.72;
    }}
    .event-bar {{
      fill: var(--event);
      opacity: 0.58;
    }}
    table {{
      width: 100%;
      border-collapse: collapse;
      font-size: 14px;
    }}
    th, td {{
      text-align: left;
      padding: 10px 8px;
      border-bottom: 1px solid var(--line);
    }}
    th {{
      color: var(--muted);
      font-size: 12px;
      letter-spacing: 0.08em;
      text-transform: uppercase;
    }}
  </style>
</head>
<body>
  <div class="wrap">
    <h1>FrictionGraph Event Comparison</h1>
    <p class="sub">Comparing baseline calm windows with the {event_name} window using tradeable friction scores.</p>

    <div class="grid">
      <div class="card"><div class="label">Baseline Mean</div><div class="value" id="baselineMean"></div></div>
      <div class="card"><div class="label">Event Mean</div><div class="value" id="eventMean"></div></div>
      <div class="card"><div class="label">Baseline P05</div><div class="value" id="baselineP05"></div></div>
      <div class="card"><div class="label">Event P05</div><div class="value" id="eventP05"></div></div>
      <div class="card"><div class="label">Baseline Min</div><div class="value" id="baselineMin"></div></div>
      <div class="card"><div class="label">Event Min</div><div class="value" id="eventMin"></div></div>
    </div>

    <div class="panel">
      <h2>Scatter Comparison</h2>
      <div class="legend">
        <span><span class="swatch baseline"></span>Baseline</span>
        <span><span class="swatch event"></span>Event</span>
      </div>
      <svg id="scatter" viewBox="0 0 1000 340" preserveAspectRatio="none"></svg>
    </div>

    <div class="panel">
      <h2>Histogram Comparison</h2>
      <div class="legend">
        <span><span class="swatch baseline"></span>Baseline</span>
        <span><span class="swatch event"></span>Event</span>
      </div>
      <svg id="histogram" viewBox="0 0 1000 340" preserveAspectRatio="none"></svg>
    </div>

    <div class="panel">
      <h2>First 15 Event Samples</h2>
      <table>
        <thead>
          <tr>
            <th>Window</th>
            <th>Analysis Time</th>
            <th>Friction Score</th>
            <th>Raw Min</th>
            <th>Raw Max</th>
            <th>Total Cycles</th>
          </tr>
        </thead>
        <tbody id="eventTable"></tbody>
      </table>
    </div>
  </div>

  <script id="comparison-data" type="application/json">{json.dumps(payload)}</script>
  <script>
    const payload = JSON.parse(document.getElementById("comparison-data").textContent);
    const baseline = payload.baseline;
    const eventData = payload.event;
    const fmt = (value, digits = 6) => Number(value).toFixed(digits);

    document.getElementById("baselineMean").textContent = fmt(baseline.summary.mean_friction_score);
    document.getElementById("eventMean").textContent = fmt(eventData.summary.mean_friction_score);
    document.getElementById("baselineP05").textContent = fmt(baseline.summary.p05_friction_score);
    document.getElementById("eventP05").textContent = fmt(eventData.summary.p05_friction_score);
    document.getElementById("baselineMin").textContent = fmt(baseline.summary.min_friction_score);
    document.getElementById("eventMin").textContent = fmt(eventData.summary.min_friction_score);

    function drawScatter() {{
      const svg = document.getElementById("scatter");
      const width = 1000;
      const height = 340;
      const pad = {{ left: 60, right: 20, top: 20, bottom: 40 }};
      const innerW = width - pad.left - pad.right;
      const innerH = height - pad.top - pad.bottom;
      const baselineScores = baseline.samples.map(sample => sample.friction_score);
      const eventScores = eventData.samples.map(sample => sample.friction_score);
      const allScores = baselineScores.concat(eventScores);
      const minY = Math.min(...allScores);
      const maxY = Math.max(...allScores);
      const ySpan = maxY - minY || 1;
      const zeroY = pad.top + (maxY / ySpan) * innerH;

      let markup = `
        <line class="axis" x1="${{pad.left}}" y1="${{height - pad.bottom}}" x2="${{width - pad.right}}" y2="${{height - pad.bottom}}"></line>
        <line class="axis" x1="${{pad.left}}" y1="${{pad.top}}" x2="${{pad.left}}" y2="${{height - pad.bottom}}"></line>
        <line class="zero-line" x1="${{pad.left}}" y1="${{zeroY}}" x2="${{width - pad.right}}" y2="${{zeroY}}"></line>
      `;

      baseline.samples.forEach((sample, index) => {{
        const x = pad.left + (index / Math.max(baseline.samples.length - 1, 1)) * innerW;
        const y = pad.top + ((maxY - sample.friction_score) / ySpan) * innerH;
        markup += `<circle class="baseline-point" cx="${{x}}" cy="${{y}}" r="3.8"></circle>`;
      }});

      eventData.samples.forEach((sample, index) => {{
        const x = pad.left + (index / Math.max(eventData.samples.length - 1, 1)) * innerW;
        const y = pad.top + ((maxY - sample.friction_score) / ySpan) * innerH;
        markup += `<circle class="event-point" cx="${{x}}" cy="${{y}}" r="3.8"></circle>`;
      }});

      markup += `
        <text x="${{pad.left}}" y="${{pad.top - 4}}" font-size="12" fill="#5c6a70">max: ${{fmt(maxY)}}</text>
        <text x="${{pad.left}}" y="${{height - 8}}" font-size="12" fill="#5c6a70">min: ${{fmt(minY)}}</text>
      `;

      svg.innerHTML = markup;
    }}

    function drawHistogram() {{
      const svg = document.getElementById("histogram");
      const width = 1000;
      const height = 340;
      const pad = {{ left: 60, right: 20, top: 20, bottom: 40 }};
      const innerW = width - pad.left - pad.right;
      const innerH = height - pad.top - pad.bottom;
      const baselineScores = baseline.samples.map(sample => sample.friction_score);
      const eventScores = eventData.samples.map(sample => sample.friction_score);
      const allScores = baselineScores.concat(eventScores);
      const min = Math.min(...allScores);
      const max = Math.max(...allScores);
      const bins = 18;
      const span = max - min || 1;
      const bucketSize = span / bins;
      const baselineCounts = Array.from({{ length: bins }}, () => 0);
      const eventCounts = Array.from({{ length: bins }}, () => 0);

      baselineScores.forEach(value => {{
        let index = Math.floor((value - min) / bucketSize);
        if (index >= bins) index = bins - 1;
        baselineCounts[index] += 1;
      }});

      eventScores.forEach(value => {{
        let index = Math.floor((value - min) / bucketSize);
        if (index >= bins) index = bins - 1;
        eventCounts[index] += 1;
      }});

      const maxCount = Math.max(...baselineCounts, ...eventCounts, 1);
      const groupW = innerW / bins;

      let markup = `
        <line class="axis" x1="${{pad.left}}" y1="${{height - pad.bottom}}" x2="${{width - pad.right}}" y2="${{height - pad.bottom}}"></line>
        <line class="axis" x1="${{pad.left}}" y1="${{pad.top}}" x2="${{pad.left}}" y2="${{height - pad.bottom}}"></line>
      `;

      baselineCounts.forEach((count, index) => {{
        const barHeight = (count / maxCount) * innerH;
        const x = pad.left + index * groupW + 2;
        const y = height - pad.bottom - barHeight;
        const w = Math.max(groupW / 2 - 4, 1);
        markup += `<rect class="baseline-bar" x="${{x}}" y="${{y}}" width="${{w}}" height="${{barHeight}}"></rect>`;
      }});

      eventCounts.forEach((count, index) => {{
        const barHeight = (count / maxCount) * innerH;
        const x = pad.left + index * groupW + groupW / 2 + 2;
        const y = height - pad.bottom - barHeight;
        const w = Math.max(groupW / 2 - 4, 1);
        markup += `<rect class="event-bar" x="${{x}}" y="${{y}}" width="${{w}}" height="${{barHeight}}"></rect>`;
      }});

      svg.innerHTML = markup;
    }}

    function fillEventTable() {{
      const tbody = document.getElementById("eventTable");
      tbody.innerHTML = eventData.samples.slice(0, 15).map(sample => `
        <tr>
          <td>${{sample.window_name}}</td>
          <td>${{sample.analysis_time}}</td>
          <td>${{fmt(sample.friction_score)}}</td>
          <td>${{fmt(sample.raw_min_score)}}</td>
          <td>${{fmt(sample.raw_max_score)}}</td>
          <td>${{sample.num_cycles}}</td>
        </tr>
      `).join("");
    }}

    drawScatter();
    drawHistogram();
    fillEventTable();
  </script>
</body>
</html>
"""

    output_path.write_text(html, encoding="utf-8")


def write_event_replay_report(
    points: list[EventReplayPoint],
    summary: EventReplaySummary,
    event_name: str,
    anchor,
    output_path: Path,
) -> None:
    output_path.parent.mkdir(parents=True, exist_ok=True)

    payload = {
        "event_name": event_name,
        "anchor": anchor.isoformat(),
        "summary": {
            "point_count": summary.point_count,
            "mean_friction_score": summary.mean_friction_score,
            "min_friction_score": summary.min_friction_score,
            "max_friction_score": summary.max_friction_score,
        },
        "points": [
            {
                "analysis_time": point.analysis_time.isoformat(),
                "friction_score": point.friction_score,
                "raw_min_score": point.raw_min_score,
                "raw_max_score": point.raw_max_score,
                "num_cycles": point.num_cycles,
                "winning_cycle_path": point.winning_cycle_path,
                "winning_cycle_raw_score": point.winning_cycle_raw_score,
                "leg_details": point.leg_details,
            }
            for point in points
        ],
    }

    html = f"""<!DOCTYPE html>
<html lang="en">
<head>
  <meta charset="UTF-8">
  <meta name="viewport" content="width=device-width, initial-scale=1.0">
  <title>FrictionGraph Replay</title>
  <style>
    :root {{
      --bg: #f5efe5;
      --panel: #fffdf8;
      --ink: #182126;
      --muted: #5c6870;
      --event: #b45309;
      --accent: #0f766e;
      --danger: #b91c1c;
      --line: #d9d0c3;
    }}
    * {{ box-sizing: border-box; }}
    body {{
      margin: 0;
      font-family: Georgia, "Times New Roman", serif;
      color: var(--ink);
      background:
        radial-gradient(circle at top left, #fdf8ef 0, #f5efe5 45%, #ece4d8 100%);
    }}
    .wrap {{
      max-width: 1280px;
      margin: 0 auto;
      padding: 32px 20px 56px;
    }}
    h1 {{
      margin: 0 0 6px;
      font-size: 42px;
      line-height: 1.05;
    }}
    .sub {{
      margin: 0 0 24px;
      color: var(--muted);
      font-size: 18px;
    }}
    .grid {{
      display: grid;
      grid-template-columns: repeat(auto-fit, minmax(220px, 1fr));
      gap: 14px;
      margin-bottom: 24px;
    }}
    .card {{
      background: var(--panel);
      border: 1px solid var(--line);
      border-radius: 18px;
      padding: 16px;
      box-shadow: 0 8px 22px rgba(37, 29, 22, 0.06);
    }}
    .label {{
      color: var(--muted);
      font-size: 12px;
      letter-spacing: 0.08em;
      text-transform: uppercase;
    }}
    .value {{
      margin-top: 8px;
      font-size: 28px;
      font-weight: 700;
    }}
    .panel {{
      background: var(--panel);
      border: 1px solid var(--line);
      border-radius: 24px;
      padding: 20px;
      margin-bottom: 24px;
      box-shadow: 0 10px 24px rgba(37, 29, 22, 0.06);
    }}
    .panel h2 {{
      margin: 0 0 12px;
      font-size: 24px;
    }}
    .note {{
      color: var(--muted);
      font-size: 14px;
      margin-top: 10px;
    }}
    svg {{
      width: 100%;
      height: auto;
      display: block;
    }}
    .axis {{
      stroke: #8f877b;
      stroke-width: 1;
    }}
    .zero-line {{
      stroke: var(--danger);
      stroke-width: 1.5;
      stroke-dasharray: 6 4;
    }}
    .anchor-line {{
      stroke: var(--event);
      stroke-width: 2;
      stroke-dasharray: 5 5;
    }}
    .replay-line {{
      fill: none;
      stroke: var(--accent);
      stroke-width: 2.5;
    }}
    .replay-point {{
      fill: var(--event);
      opacity: 0.72;
    }}
    .tooltip {{
      position: fixed;
      z-index: 1000;
      max-width: 360px;
      padding: 10px 12px;
      border: 1px solid var(--line);
      border-radius: 12px;
      background: rgba(255, 253, 248, 0.97);
      color: var(--ink);
      box-shadow: 0 10px 24px rgba(37, 29, 22, 0.16);
      font-size: 12px;
      line-height: 1.45;
      pointer-events: none;
      white-space: normal;
    }}
    .tooltip.hidden {{
      display: none;
    }}
    table {{
      width: 100%;
      border-collapse: collapse;
      font-size: 14px;
    }}
    th, td {{
      text-align: left;
      padding: 10px 8px;
      border-bottom: 1px solid var(--line);
    }}
    th {{
      color: var(--muted);
      font-size: 12px;
      letter-spacing: 0.08em;
      text-transform: uppercase;
    }}
  </style>
</head>
<body>
  <div class="wrap">
    <h1>FrictionGraph Replay</h1>
    <p class="sub">Real-time style replay around {event_name}. Each point is computed at a fixed cadence using the latest-known quotes before that timestamp.</p>

    <div class="grid">
      <div class="card"><div class="label">Anchor Time</div><div class="value" style="font-size:20px" id="anchorTime"></div></div>
      <div class="card"><div class="label">Replay Points</div><div class="value" id="pointCount"></div></div>
      <div class="card"><div class="label">Mean Friction (×10^-5)</div><div class="value" id="meanFriction"></div></div>
      <div class="card"><div class="label">Min Friction (×10^-5)</div><div class="value" id="minFriction"></div></div>
      <div class="card"><div class="label">Max Friction (×10^-5)</div><div class="value" id="maxFriction"></div></div>
    </div>

    <div class="panel">
      <h2>Replay Timeline</h2>
      <svg id="timeline" viewBox="0 0 1100 360" preserveAspectRatio="none"></svg>
      <div class="note">The orange dashed line marks the replay anchor. The teal line connects friction scores over real replay time. Y-axis labels are shown in units of ×10^-5.</div>
    </div>

    <div class="panel">
      <h2>First 20 Replay Points</h2>
      <table>
        <thead>
          <tr>
            <th>Analysis Time</th>
            <th>Friction Score</th>
            <th>Raw Min Score</th>
            <th>Raw Max Score</th>
            <th>Total Cycles</th>
          </tr>
        </thead>
        <tbody id="replayTable"></tbody>
      </table>
    </div>
  </div>
  <div id="tooltip" class="tooltip hidden"></div>

  <script id="replay-data" type="application/json">{json.dumps(payload)}</script>
  <script>
    const payload = JSON.parse(document.getElementById("replay-data").textContent);
    const summary = payload.summary;
    const points = payload.points;
    const anchor = new Date(payload.anchor);
    const fmt = (value, digits = 6) => Number(value).toFixed(digits);
    const fmtScaled = (value, digits = 2) => (Number(value) * 1e5).toFixed(digits);

    document.getElementById("anchorTime").textContent = payload.anchor;
    document.getElementById("pointCount").textContent = summary.point_count;
    document.getElementById("meanFriction").textContent = fmtScaled(summary.mean_friction_score);
    document.getElementById("minFriction").textContent = fmtScaled(summary.min_friction_score);
    document.getElementById("maxFriction").textContent = fmtScaled(summary.max_friction_score);
    const tooltip = document.getElementById("tooltip");

    function drawTimeline() {{
      const svg = document.getElementById("timeline");
      const width = 1100;
      const height = 360;
      const pad = {{ left: 70, right: 24, top: 24, bottom: 42 }};
      const innerW = width - pad.left - pad.right;
      const innerH = height - pad.top - pad.bottom;
      const scores = points.map(point => point.friction_score);
      const minY = Math.min(...scores);
      const maxY = Math.max(...scores);
      const ySpan = maxY - minY || 1;
      const firstTime = new Date(points[0].analysis_time).getTime();
      const lastTime = new Date(points[points.length - 1].analysis_time).getTime();
      const xSpan = Math.max(lastTime - firstTime, 1);
      const zeroY = pad.top + ((maxY - 0) / ySpan) * innerH;
      const anchorX = pad.left + ((anchor.getTime() - firstTime) / xSpan) * innerW;
      const xTickCount = 6;
      const yTickCount = 5;

      const pathParts = [];
      let pointMarkup = "";
      let xTickMarkup = "";
      let yTickMarkup = "";

      points.forEach((point, index) => {{
        const timeValue = new Date(point.analysis_time).getTime();
        const x = pad.left + ((timeValue - firstTime) / xSpan) * innerW;
        const y = pad.top + ((maxY - point.friction_score) / ySpan) * innerH;

        pathParts.push(`${{index === 0 ? "M" : "L"}}${{x}},${{y}}`);
        pointMarkup += `<circle class="replay-point" data-index="${{index}}" cx="${{x}}" cy="${{y}}" r="3.5"></circle>`;
      }});

      for (let i = 0; i < xTickCount; i += 1) {{
        const ratio = i / (xTickCount - 1);
        const x = pad.left + ratio * innerW;
        const timestamp = new Date(firstTime + ratio * xSpan);
        const label = timestamp.toISOString().slice(5, 16).replace("T", " ");
        xTickMarkup += `
          <line class="axis" x1="${{x}}" y1="${{height - pad.bottom}}" x2="${{x}}" y2="${{height - pad.bottom + 6}}"></line>
          <text x="${{x - 24}}" y="${{height - pad.bottom + 20}}" font-size="11" fill="#5c6870">${{label}}</text>
        `;
      }}

      for (let i = 0; i < yTickCount; i += 1) {{
        const ratio = i / (yTickCount - 1);
        const value = maxY - ratio * ySpan;
        const y = pad.top + ratio * innerH;
        yTickMarkup += `
          <line class="axis" x1="${{pad.left - 6}}" y1="${{y}}" x2="${{pad.left}}" y2="${{y}}"></line>
          <text x="${{pad.left - 62}}" y="${{y + 4}}" font-size="11" fill="#5c6870">${{fmtScaled(value)}}</text>
        `;
      }}

      svg.innerHTML = `
        <line class="axis" x1="${{pad.left}}" y1="${{height - pad.bottom}}" x2="${{width - pad.right}}" y2="${{height - pad.bottom}}"></line>
        <line class="axis" x1="${{pad.left}}" y1="${{pad.top}}" x2="${{pad.left}}" y2="${{height - pad.bottom}}"></line>
        <line class="zero-line" x1="${{pad.left}}" y1="${{zeroY}}" x2="${{width - pad.right}}" y2="${{zeroY}}"></line>
        <line class="anchor-line" x1="${{anchorX}}" y1="${{pad.top}}" x2="${{anchorX}}" y2="${{height - pad.bottom}}"></line>
        ${{xTickMarkup}}
        ${{yTickMarkup}}
        <path class="replay-line" d="${{pathParts.join(" ")}}"></path>
        ${{pointMarkup}}
        <text x="${{pad.left}}" y="${{pad.top - 6}}" font-size="12" fill="#5c6870">max: ${{fmtScaled(maxY)}} ×10^-5</text>
        <text x="${{pad.left}}" y="${{height - 10}}" font-size="12" fill="#5c6870">min: ${{fmtScaled(minY)}} ×10^-5</text>
        <text x="${{anchorX + 6}}" y="${{pad.top + 14}}" font-size="12" fill="#b45309">replay anchor</text>
      `;

      svg.querySelectorAll(".replay-point").forEach((node) => {{
        node.addEventListener("mouseenter", (event) => {{
          const point = points[Number(node.dataset.index)];
          tooltip.innerHTML = buildTooltipHtml(point);
          tooltip.classList.remove("hidden");
          moveTooltip(event);
        }});

        node.addEventListener("mousemove", (event) => {{
          moveTooltip(event);
        }});

        node.addEventListener("mouseleave", () => {{
          tooltip.classList.add("hidden");
        }});
      }});
    }}

    function moveTooltip(event) {{
      tooltip.style.left = `${{event.clientX + 14}}px`;
      tooltip.style.top = `${{event.clientY + 14}}px`;
    }}

    function buildTooltipHtml(point) {{
      const legs = point.leg_details.map((leg) => `
        <div>
          <strong>${{leg.edge}}</strong>
          via ${{leg.source_instrument}}
          (${{leg.direction}})
          <br>
          tick: ${{leg.timestamp}}
          <br>
          age: ${{Number(leg.age_seconds).toFixed(1)}}s
        </div>
      `).join('<hr style="border:none;border-top:1px solid #e6dfd3;margin:8px 0;">');

      return `
        <div><strong>analysis time</strong>: ${{point.analysis_time}}</div>
        <div><strong>friction</strong>: ${{fmt(point.friction_score)}}</div>
        <div><strong>winning cycle</strong>: ${{point.winning_cycle_path}}</div>
        <div><strong>raw cycle score</strong>: ${{fmt(point.winning_cycle_raw_score)}}</div>
        <div><strong>total cycles</strong>: ${{point.num_cycles}}</div>
        <hr style="border:none;border-top:1px solid #e6dfd3;margin:8px 0;">
        ${{legs}}
      `;
    }}

    function fillReplayTable() {{
      const tbody = document.getElementById("replayTable");
      tbody.innerHTML = points.slice(0, 20).map(point => `
        <tr>
          <td>${{point.analysis_time}}</td>
          <td>${{fmt(point.friction_score)}}</td>
          <td>${{fmt(point.raw_min_score)}}</td>
          <td>${{fmt(point.raw_max_score)}}</td>
          <td>${{point.num_cycles}}</td>
        </tr>
      `).join("");
    }}

    drawTimeline();
    fillReplayTable();
  </script>
</body>
</html>
"""

    output_path.write_text(html, encoding="utf-8")


def write_spike_scan_report(
    points: list[EventReplayPoint],
    summary: SpikeScanSummary,
    dataset_name: str,
    output_path: Path,
    csv_path: Path,
) -> None:
    output_path.parent.mkdir(parents=True, exist_ok=True)
    csv_path.parent.mkdir(parents=True, exist_ok=True)

    with csv_path.open("w", encoding="utf-8", newline="") as handle:
        writer = csv.writer(handle)
        writer.writerow(
            [
                "analysis_time",
                "friction_score",
                "winning_cycle_path",
                "winning_cycle_raw_score",
                "num_cycles",
                "leg_1",
                "leg_2",
                "leg_3",
            ]
        )
        for point in points:
            legs = [
                (
                    f"{leg['edge']} via {leg['source_instrument']} "
                    f"@ {leg['timestamp']} age={float(leg['age_seconds']):.1f}s"
                )
                for leg in point.leg_details
            ]
            writer.writerow(
                [
                    point.analysis_time.isoformat(),
                    point.friction_score,
                    point.winning_cycle_path,
                    point.winning_cycle_raw_score,
                    point.num_cycles,
                    legs[0] if len(legs) > 0 else "",
                    legs[1] if len(legs) > 1 else "",
                    legs[2] if len(legs) > 2 else "",
                ]
            )

    payload = {
        "dataset_name": dataset_name,
        "summary": {
            "point_count": summary.point_count,
            "mean_friction_score": summary.mean_friction_score,
            "min_friction_score": summary.min_friction_score,
            "max_friction_score": summary.max_friction_score,
            "start": summary.start.isoformat(),
            "end": summary.end.isoformat(),
            "step_seconds": summary.step_seconds,
        },
        "points": [
            {
                "analysis_time": point.analysis_time.isoformat(),
                "friction_score": point.friction_score,
                "winning_cycle_path": point.winning_cycle_path,
                "winning_cycle_raw_score": point.winning_cycle_raw_score,
                "num_cycles": point.num_cycles,
                "leg_details": point.leg_details,
            }
            for point in points
        ],
    }

    html = f"""<!DOCTYPE html>
<html lang="en">
<head>
  <meta charset="UTF-8">
  <meta name="viewport" content="width=device-width, initial-scale=1.0">
  <title>FrictionGraph Spike Scan</title>
  <style>
    :root {{
      --bg: #f5efe5;
      --panel: #fffdf8;
      --ink: #182126;
      --muted: #5c6870;
      --accent: #0f766e;
      --event: #b45309;
      --line: #d9d0c3;
    }}
    * {{ box-sizing: border-box; }}
    body {{
      margin: 0;
      font-family: Georgia, "Times New Roman", serif;
      color: var(--ink);
      background: radial-gradient(circle at top left, #fdf8ef 0, #f5efe5 45%, #ece4d8 100%);
    }}
    .wrap {{
      max-width: 1280px;
      margin: 0 auto;
      padding: 32px 20px 56px;
    }}
    h1 {{
      margin: 0 0 6px;
      font-size: 42px;
      line-height: 1.05;
    }}
    .sub {{
      margin: 0 0 24px;
      color: var(--muted);
      font-size: 18px;
    }}
    .grid {{
      display: grid;
      grid-template-columns: repeat(auto-fit, minmax(220px, 1fr));
      gap: 14px;
      margin-bottom: 24px;
    }}
    .card {{
      background: var(--panel);
      border: 1px solid var(--line);
      border-radius: 18px;
      padding: 16px;
      box-shadow: 0 8px 22px rgba(37, 29, 22, 0.06);
    }}
    .label {{
      color: var(--muted);
      font-size: 12px;
      letter-spacing: 0.08em;
      text-transform: uppercase;
    }}
    .value {{
      margin-top: 8px;
      font-size: 28px;
      font-weight: 700;
    }}
    .panel {{
      background: var(--panel);
      border: 1px solid var(--line);
      border-radius: 24px;
      padding: 20px;
      margin-bottom: 24px;
      box-shadow: 0 10px 24px rgba(37, 29, 22, 0.06);
    }}
    .panel h2 {{
      margin: 0 0 12px;
      font-size: 24px;
    }}
    .note {{
      color: var(--muted);
      font-size: 14px;
      margin-top: 10px;
    }}
    table {{
      width: 100%;
      border-collapse: collapse;
      font-size: 14px;
    }}
    th, td {{
      text-align: left;
      padding: 10px 8px;
      border-bottom: 1px solid var(--line);
      vertical-align: top;
    }}
    th {{
      color: var(--muted);
      font-size: 12px;
      letter-spacing: 0.08em;
      text-transform: uppercase;
    }}
    .legs {{
      color: #314047;
      font-size: 13px;
      line-height: 1.45;
    }}
    .legs div {{
      margin-bottom: 8px;
    }}
    svg {{
      width: 100%;
      height: auto;
      display: block;
    }}
    .axis {{
      stroke: #8f877b;
      stroke-width: 1;
    }}
    .timeline-line {{
      fill: none;
      stroke: var(--accent);
      stroke-width: 2;
    }}
    .timeline-point {{
      fill: var(--event);
      opacity: 0.78;
    }}
    .navigator-line {{
      fill: none;
      stroke: #97b9b4;
      stroke-width: 1.5;
    }}
    .window-overlay {{
      fill: rgba(180, 83, 9, 0.12);
      stroke: #b45309;
      stroke-width: 1.5;
    }}
    .slider-grid {{
      display: grid;
      grid-template-columns: 1fr 1fr;
      gap: 14px;
      margin-top: 14px;
    }}
    .slider-label {{
      color: var(--muted);
      font-size: 12px;
      letter-spacing: 0.06em;
      text-transform: uppercase;
      margin-bottom: 6px;
    }}
    .slider-readout {{
      color: var(--ink);
      font-size: 13px;
      margin-top: 6px;
    }}
    input[type="range"] {{
      width: 100%;
    }}
    .tooltip {{
      position: fixed;
      z-index: 1000;
      max-width: 360px;
      padding: 10px 12px;
      border: 1px solid var(--line);
      border-radius: 12px;
      background: rgba(255, 253, 248, 0.97);
      color: var(--ink);
      box-shadow: 0 10px 24px rgba(37, 29, 22, 0.16);
      font-size: 12px;
      line-height: 1.45;
      pointer-events: none;
      white-space: normal;
    }}
    .tooltip.hidden {{
      display: none;
    }}
  </style>
</head>
<body>
  <div class="wrap">
    <h1>FrictionGraph Spike Scan</h1>
    <p class="sub">Top friction spikes found across dataset {dataset_name} using fixed-cadence replay scanning.</p>

    <div class="grid">
      <div class="card"><div class="label">Dataset Range</div><div class="value" style="font-size:18px" id="datasetRange"></div></div>
      <div class="card"><div class="label">Replay Step</div><div class="value" id="stepSeconds"></div></div>
      <div class="card"><div class="label">Points Scanned</div><div class="value" id="pointCount"></div></div>
      <div class="card"><div class="label">Top Spikes Kept</div><div class="value" id="topSpikeCount"></div></div>
      <div class="card"><div class="label">Mean Friction</div><div class="value" id="meanFriction"></div></div>
      <div class="card"><div class="label">Deepest Spike</div><div class="value" id="minFriction"></div></div>
      <div class="card"><div class="label">Least Negative</div><div class="value" id="maxFriction"></div></div>
    </div>

    <div class="panel">
      <h2>Spike Timeline</h2>
      <svg id="mainTimeline" viewBox="0 0 1100 360" preserveAspectRatio="none"></svg>
      <svg id="navigatorTimeline" viewBox="0 0 1100 120" preserveAspectRatio="none"></svg>
      <div class="slider-grid">
        <div>
          <div class="slider-label">Window Start</div>
          <input id="startSlider" type="range" min="0" max="0" value="0">
          <div class="slider-readout" id="startReadout"></div>
        </div>
        <div>
          <div class="slider-label">Window End</div>
          <input id="endSlider" type="range" min="0" max="0" value="0">
          <div class="slider-readout" id="endReadout"></div>
        </div>
      </div>
      <div class="note">The main chart shows the currently selected time window. The bottom navigator shows all kept spikes; drag the sliders to move the viewing window.</div>
    </div>

    <div class="panel">
      <h2>Top Spikes</h2>
      <table>
        <thead>
          <tr>
            <th>Rank</th>
            <th>Analysis Time</th>
            <th>Friction</th>
            <th>Winning Cycle</th>
            <th>Raw Score</th>
            <th>Total Cycles</th>
            <th>Leg Details</th>
          </tr>
        </thead>
        <tbody id="spikeTable"></tbody>
      </table>
      <div class="note">Rows are sorted from the deepest friction spike upward.</div>
    </div>
  </div>
  <div id="tooltip" class="tooltip hidden"></div>

  <script id="spike-data" type="application/json">{json.dumps(payload)}</script>
  <script>
    const payload = JSON.parse(document.getElementById("spike-data").textContent);
    const summary = payload.summary;
    const points = payload.points;
    const fmt = (value, digits = 6) => Number(value).toFixed(digits);
    const fmtScaled = (value, digits = 2) => (Number(value) * 1e5).toFixed(digits);
    const tooltip = document.getElementById("tooltip");

    document.getElementById("datasetRange").textContent = `${{summary.start}} -> ${{summary.end}}`;
    document.getElementById("stepSeconds").textContent = `${{summary.step_seconds}}s`;
    document.getElementById("pointCount").textContent = summary.point_count;
    document.getElementById("topSpikeCount").textContent = points.length;
    document.getElementById("meanFriction").textContent = fmt(summary.mean_friction_score);
    document.getElementById("minFriction").textContent = fmt(summary.min_friction_score);
    document.getElementById("maxFriction").textContent = fmt(summary.max_friction_score);

    const sortedByTime = [...points].sort(
      (a, b) => new Date(a.analysis_time).getTime() - new Date(b.analysis_time).getTime()
    );

    const startSlider = document.getElementById("startSlider");
    const endSlider = document.getElementById("endSlider");
    startSlider.max = Math.max(sortedByTime.length - 2, 0);
    endSlider.max = Math.max(sortedByTime.length - 1, 0);
    startSlider.value = 0;
    endSlider.value = Math.max(sortedByTime.length - 1, 0);

    startSlider.addEventListener("input", () => syncAndRender("start"));
    endSlider.addEventListener("input", () => syncAndRender("end"));

    function syncAndRender(source = "") {{
      let startIndex = Number(startSlider.value);
      let endIndex = Number(endSlider.value);

      if (startIndex >= endIndex) {{
        if (source === "start") {{
          startIndex = Math.max(0, endIndex - 1);
          startSlider.value = startIndex;
        }} else {{
          endIndex = Math.min(sortedByTime.length - 1, startIndex + 1);
          endSlider.value = endIndex;
        }}
      }}

      document.getElementById("startReadout").textContent = sortedByTime[startIndex].analysis_time;
      document.getElementById("endReadout").textContent = sortedByTime[endIndex].analysis_time;

      drawNavigator(startIndex, endIndex);
      drawMainTimeline(startIndex, endIndex);
    }}

    function drawNavigator(startIndex, endIndex) {{
      const svg = document.getElementById("navigatorTimeline");
      const width = 1100;
      const height = 120;
      const pad = {{ left: 70, right: 24, top: 12, bottom: 24 }};
      const innerW = width - pad.left - pad.right;
      const innerH = height - pad.top - pad.bottom;
      const scores = sortedByTime.map(point => point.friction_score);
      const minY = Math.min(...scores);
      const maxY = Math.max(...scores);
      const ySpan = maxY - minY || 1;
      const firstTime = new Date(sortedByTime[0].analysis_time).getTime();
      const lastTime = new Date(sortedByTime[sortedByTime.length - 1].analysis_time).getTime();
      const xSpan = Math.max(lastTime - firstTime, 1);

      const pathParts = [];
      let pointMarkup = "";
      sortedByTime.forEach((point, index) => {{
        const timeValue = new Date(point.analysis_time).getTime();
        const x = pad.left + ((timeValue - firstTime) / xSpan) * innerW;
        const y = pad.top + ((maxY - point.friction_score) / ySpan) * innerH;
        pathParts.push(`${{index === 0 ? "M" : "L"}}${{x}},${{y}}`);
        pointMarkup += `<circle class="timeline-point" cx="${{x}}" cy="${{y}}" r="2.5"></circle>`;
      }});

      const startTime = new Date(sortedByTime[startIndex].analysis_time).getTime();
      const endTime = new Date(sortedByTime[endIndex].analysis_time).getTime();
      const x1 = pad.left + ((startTime - firstTime) / xSpan) * innerW;
      const x2 = pad.left + ((endTime - firstTime) / xSpan) * innerW;

      svg.innerHTML = `
        <line class="axis" x1="${{pad.left}}" y1="${{height - pad.bottom}}" x2="${{width - pad.right}}" y2="${{height - pad.bottom}}"></line>
        <line class="axis" x1="${{pad.left}}" y1="${{pad.top}}" x2="${{pad.left}}" y2="${{height - pad.bottom}}"></line>
        <path class="navigator-line" d="${{pathParts.join(" ")}}"></path>
        ${{pointMarkup}}
        <rect class="window-overlay" x="${{x1}}" y="${{pad.top}}" width="${{Math.max(x2 - x1, 2)}}"
          height="${{innerH}}"></rect>
      `;
    }}

    function drawMainTimeline(startIndex, endIndex) {{
      const svg = document.getElementById("mainTimeline");
      const width = 1100;
      const height = 360;
      const pad = {{ left: 70, right: 24, top: 24, bottom: 42 }};
      const innerW = width - pad.left - pad.right;
      const innerH = height - pad.top - pad.bottom;
      const visible = sortedByTime.slice(startIndex, endIndex + 1);
      const scores = visible.map(point => point.friction_score);
      const minY = Math.min(...scores);
      const maxY = Math.max(...scores);
      const ySpan = maxY - minY || 1;
      const firstTime = new Date(visible[0].analysis_time).getTime();
      const lastTime = new Date(visible[visible.length - 1].analysis_time).getTime();
      const xSpan = Math.max(lastTime - firstTime, 1);
      const xTickCount = 6;
      const yTickCount = 5;

      const pathParts = [];
      let pointMarkup = "";
      let xTickMarkup = "";
      let yTickMarkup = "";

      visible.forEach((point, index) => {{
        const timeValue = new Date(point.analysis_time).getTime();
        const x = pad.left + ((timeValue - firstTime) / xSpan) * innerW;
        const y = pad.top + ((maxY - point.friction_score) / ySpan) * innerH;
        pathParts.push(`${{index === 0 ? "M" : "L"}}${{x}},${{y}}`);
        pointMarkup += `<circle class="timeline-point" data-index="${{startIndex + index}}" cx="${{x}}" cy="${{y}}" r="4"></circle>`;
      }});

      for (let i = 0; i < xTickCount; i += 1) {{
        const ratio = i / (xTickCount - 1);
        const x = pad.left + ratio * innerW;
        const timestamp = new Date(firstTime + ratio * xSpan);
        const label = timestamp.toISOString().slice(5, 16).replace("T", " ");
        xTickMarkup += `
          <line class="axis" x1="${{x}}" y1="${{height - pad.bottom}}" x2="${{x}}" y2="${{height - pad.bottom + 6}}"></line>
          <text x="${{x - 24}}" y="${{height - pad.bottom + 20}}" font-size="11" fill="#5c6870">${{label}}</text>
        `;
      }}

      for (let i = 0; i < yTickCount; i += 1) {{
        const ratio = i / (yTickCount - 1);
        const value = maxY - ratio * ySpan;
        const y = pad.top + ratio * innerH;
        yTickMarkup += `
          <line class="axis" x1="${{pad.left - 6}}" y1="${{y}}" x2="${{pad.left}}" y2="${{y}}"></line>
          <text x="${{pad.left - 62}}" y="${{y + 4}}" font-size="11" fill="#5c6870">${{fmtScaled(value)}}</text>
        `;
      }}

      svg.innerHTML = `
        <line class="axis" x1="${{pad.left}}" y1="${{height - pad.bottom}}" x2="${{width - pad.right}}" y2="${{height - pad.bottom}}"></line>
        <line class="axis" x1="${{pad.left}}" y1="${{pad.top}}" x2="${{pad.left}}" y2="${{height - pad.bottom}}"></line>
        ${{xTickMarkup}}
        ${{yTickMarkup}}
        <path class="timeline-line" d="${{pathParts.join(" ")}}"></path>
        ${{pointMarkup}}
        <text x="${{pad.left}}" y="${{pad.top - 6}}" font-size="12" fill="#5c6870">window max: ${{fmtScaled(maxY)}} ×10^-5</text>
        <text x="${{pad.left}}" y="${{height - 10}}" font-size="12" fill="#5c6870">window min: ${{fmtScaled(minY)}} ×10^-5</text>
      `;

      svg.querySelectorAll(".timeline-point").forEach((node) => {{
        node.addEventListener("mouseenter", (event) => {{
          const point = sortedByTime[Number(node.dataset.index)];
          tooltip.innerHTML = buildTooltipHtml(point);
          tooltip.classList.remove("hidden");
          moveTooltip(event);
        }});
        node.addEventListener("mousemove", (event) => {{
          moveTooltip(event);
        }});
        node.addEventListener("mouseleave", () => {{
          tooltip.classList.add("hidden");
        }});
      }});
    }}

    function moveTooltip(event) {{
      tooltip.style.left = `${{event.clientX + 14}}px`;
      tooltip.style.top = `${{event.clientY + 14}}px`;
    }}

    function buildTooltipHtml(point) {{
      const legs = point.leg_details.map((leg) => `
        <div>
          <strong>${{leg.edge}}</strong> via ${{leg.source_instrument}} (${{leg.direction}})
          <br>
          tick: ${{leg.timestamp}}
          <br>
          age: ${{Number(leg.age_seconds).toFixed(1)}}s
        </div>
      `).join('<hr style="border:none;border-top:1px solid #e6dfd3;margin:8px 0;">');

      return `
        <div><strong>analysis time</strong>: ${{point.analysis_time}}</div>
        <div><strong>friction</strong>: ${{fmt(point.friction_score)}}</div>
        <div><strong>winning cycle</strong>: ${{point.winning_cycle_path}}</div>
        <div><strong>raw cycle score</strong>: ${{fmt(point.winning_cycle_raw_score)}}</div>
        <div><strong>total cycles</strong>: ${{point.num_cycles}}</div>
        <hr style="border:none;border-top:1px solid #e6dfd3;margin:8px 0;">
        ${{legs}}
      `;
    }}

    document.getElementById("spikeTable").innerHTML = points.map((point, index) => {{
      const legs = point.leg_details.map((leg) => `
        <div>
          <strong>${{leg.edge}}</strong> via ${{leg.source_instrument}} (${{leg.direction}})
          <br>
          tick: ${{leg.timestamp}}
          <br>
          age: ${{Number(leg.age_seconds).toFixed(1)}}s
        </div>
      `).join("");

      return `
        <tr>
          <td>${{index + 1}}</td>
          <td>${{point.analysis_time}}</td>
          <td>${{fmt(point.friction_score)}}</td>
          <td>${{point.winning_cycle_path}}</td>
          <td>${{fmt(point.winning_cycle_raw_score)}}</td>
          <td>${{point.num_cycles}}</td>
          <td class="legs">${{legs}}</td>
        </tr>
      `;
    }}).join("");

    syncAndRender();
  </script>
</body>
</html>
"""

    output_path.write_text(html, encoding="utf-8")


def write_friction_explorer_report(
    *,
    dataset_name: str,
    summary,
    timeline_points,
    top_points,
    output_path: Path,
) -> None:
    output_path.parent.mkdir(parents=True, exist_ok=True)

    payload = {
        "dataset_name": dataset_name,
        "summary": None
        if summary is None
        else {
            "point_count": summary.point_count,
            "mean_friction_score": summary.mean_friction_score,
            "min_friction_score": summary.min_friction_score,
            "max_friction_score": summary.max_friction_score,
            "start": summary.start.isoformat(),
            "end": summary.end.isoformat(),
            "step_seconds": summary.step_seconds,
        },
        "timeline_points": [
            {
                "analysis_time": point.analysis_time.isoformat(),
                "friction_score": point.friction_score,
            }
            for point in timeline_points
        ],
        "top_points": [
            {
                "analysis_time": point.analysis_time.isoformat(),
                "friction_score": point.friction_score,
                "raw_min_score": point.raw_min_score,
                "raw_max_score": point.raw_max_score,
                "num_cycles": point.num_cycles,
                "winning_cycle_path": point.winning_cycle_path,
                "winning_cycle_raw_score": point.winning_cycle_raw_score,
                "leg_details": point.leg_details,
            }
            for point in top_points
        ],
    }

    html = f"""<!DOCTYPE html>
<html lang="en">
<head>
  <meta charset="utf-8">
  <title>FrictionGraph Explorer</title>
  <style>
    :root {{
      --bg: #f7f1e7;
      --panel: #fffdf8;
      --ink: #23313a;
      --muted: #5c6870;
      --line: #d8cbb8;
      --accent: #0f8b8d;
      --accent-soft: rgba(15, 139, 141, 0.14);
      --spike: #c76b29;
      --warn: #c75b3b;
    }}
    * {{ box-sizing: border-box; }}
    body {{
      margin: 0;
      background: linear-gradient(180deg, #fbf7ef 0%, #f7f1e7 100%);
      color: var(--ink);
      font-family: Georgia, "Times New Roman", serif;
    }}
    .wrap {{
      width: min(1380px, calc(100vw - 32px));
      margin: 20px auto 36px;
    }}
    h1 {{
      margin: 0;
      font-size: 58px;
      line-height: 1;
      letter-spacing: -0.03em;
    }}
    .sub {{
      margin: 8px 0 0;
      color: var(--muted);
      font-size: 16px;
      max-width: 980px;
    }}
    .grid {{
      display: grid;
      grid-template-columns: repeat(5, minmax(0, 1fr));
      gap: 14px;
      margin-top: 22px;
    }}
    .card, .panel {{
      background: rgba(255, 253, 248, 0.94);
      border: 1px solid var(--line);
      border-radius: 24px;
      box-shadow: 0 10px 28px rgba(37, 29, 22, 0.08);
    }}
    .card {{
      padding: 16px 18px;
    }}
    .label {{
      color: var(--muted);
      font-size: 12px;
      letter-spacing: 0.08em;
      text-transform: uppercase;
    }}
    .value {{
      margin-top: 8px;
      font-size: 19px;
      font-weight: 700;
      line-height: 1.2;
      word-break: break-word;
    }}
    .panel {{
      margin-top: 18px;
      padding: 20px 22px;
    }}
    .panel h2 {{
      margin: 0 0 14px;
      font-size: 28px;
      line-height: 1.05;
    }}
    .panel-head {{
      display: flex;
      justify-content: space-between;
      gap: 14px;
      align-items: flex-start;
    }}
    .panel-meta {{
      color: var(--muted);
      font-size: 14px;
      line-height: 1.45;
      max-width: 560px;
    }}
    .layout {{
      display: grid;
      grid-template-columns: minmax(0, 1fr) 320px;
      gap: 18px;
      align-items: start;
    }}
    .detail-panel {{
      padding: 16px 18px;
      border: 1px solid var(--line);
      border-radius: 18px;
      background: rgba(251, 247, 239, 0.92);
      min-height: 220px;
    }}
    .detail-panel h3 {{
      margin: 0 0 10px;
      font-size: 18px;
    }}
    .detail-empty {{
      color: var(--muted);
      font-size: 14px;
      line-height: 1.5;
    }}
    .detail-block {{
      margin-top: 12px;
      padding-top: 12px;
      border-top: 1px solid var(--line);
      font-size: 13px;
      line-height: 1.45;
    }}
    .detail-block:first-of-type {{
      margin-top: 0;
      padding-top: 0;
      border-top: none;
    }}
    .detail-key {{
      color: var(--muted);
      font-size: 11px;
      letter-spacing: 0.08em;
      text-transform: uppercase;
    }}
    .detail-value {{
      margin-top: 4px;
      font-size: 14px;
      font-weight: 700;
      word-break: break-word;
    }}
    svg {{
      width: 100%;
      display: block;
    }}
    .axis {{
      stroke: #9d9588;
      stroke-width: 1;
    }}
    .grid-line {{
      stroke: rgba(157, 149, 136, 0.22);
      stroke-width: 1;
    }}
    .overview-line {{
      fill: none;
      stroke: var(--accent);
      stroke-width: 1.4;
    }}
    .timeline-line {{
      fill: none;
      stroke: var(--accent);
      stroke-width: 1.8;
    }}
    .window-overlay {{
      fill: rgba(199, 107, 41, 0.16);
      stroke: rgba(199, 107, 41, 0.92);
      stroke-width: 2;
    }}
    .timeline-point {{
      fill: var(--accent);
      opacity: 0.82;
    }}
    .timeline-point.top {{
      fill: var(--spike);
      stroke: #fff7ef;
      stroke-width: 1.2;
      opacity: 1;
    }}
    .navigator-point {{
      fill: var(--accent);
      opacity: 0.55;
    }}
    .note {{
      margin-top: 10px;
      color: var(--muted);
      font-size: 14px;
      line-height: 1.45;
    }}
    .slider-grid {{
      display: grid;
      grid-template-columns: 1fr 1fr;
      gap: 16px;
      margin-top: 12px;
    }}
    .slider-label {{
      color: var(--muted);
      font-size: 12px;
      letter-spacing: 0.08em;
      text-transform: uppercase;
      margin-bottom: 6px;
    }}
    .slider-readout {{
      color: var(--ink);
      font-size: 13px;
      margin-top: 6px;
    }}
    input[type="range"] {{
      width: 100%;
    }}
    .tooltip {{
      position: fixed;
      z-index: 1000;
      max-width: 320px;
      padding: 10px 12px;
      border: 1px solid var(--line);
      border-radius: 12px;
      background: rgba(255, 253, 248, 0.98);
      color: var(--ink);
      box-shadow: 0 10px 24px rgba(37, 29, 22, 0.16);
      font-size: 12px;
      line-height: 1.45;
      pointer-events: none;
      white-space: normal;
    }}
    .tooltip.hidden {{
      display: none;
    }}
    @media (max-width: 1100px) {{
      .grid {{
        grid-template-columns: repeat(2, minmax(0, 1fr));
      }}
      .layout {{
        grid-template-columns: 1fr;
      }}
    }}
  </style>
</head>
<body>
  <div class="wrap">
    <h1>FrictionGraph Explorer</h1>
    <p class="sub">Three-layer view of dataset {dataset_name}: a compressed global overview, a full-resolution window timeline, and a detail panel for the currently selected point.</p>

    <div class="grid">
      <div class="card"><div class="label">Dataset Range</div><div class="value" style="font-size:18px" id="datasetRange"></div></div>
      <div class="card"><div class="label">Replay Step</div><div class="value" id="stepSeconds"></div></div>
      <div class="card"><div class="label">Points</div><div class="value" id="pointCount"></div></div>
      <div class="card"><div class="label">Mean Friction</div><div class="value" id="meanFriction"></div></div>
      <div class="card"><div class="label">Deepest Spike</div><div class="value" id="minFriction"></div></div>
    </div>

    <div class="panel">
      <div class="panel-head">
        <h2>Overview</h2>
        <div class="panel-meta">This layer compresses the full minute-level timeline into hourly worst-case friction, so you can see where clusters live without forcing the browser to render every point at full scale.</div>
      </div>
      <svg id="overviewTimeline" viewBox="0 0 1200 180" preserveAspectRatio="none"></svg>
      <div class="slider-grid">
        <div>
          <div class="slider-label">Window Start</div>
          <input id="startSlider" type="range" min="0" max="0" value="0">
          <div class="slider-readout" id="startReadout"></div>
        </div>
        <div>
          <div class="slider-label">Window End</div>
          <input id="endSlider" type="range" min="0" max="0" value="0">
          <div class="slider-readout" id="endReadout"></div>
        </div>
      </div>
    </div>

    <div class="panel">
      <div class="panel-head">
        <h2>Window Timeline</h2>
        <div class="panel-meta">This layer shows the selected time window using the full minute-resolution timeline. Orange points are ranked top spikes; teal points are regular replay points.</div>
      </div>
      <div class="layout">
        <div>
          <svg id="mainTimeline" viewBox="0 0 1200 420" preserveAspectRatio="none"></svg>
          <div class="note">Hover any point for a quick readout. Click a highlighted spike to pin its full chain breakdown in the detail panel.</div>
        </div>
        <div class="detail-panel">
          <h3>Point Detail</h3>
          <div id="detailContent" class="detail-empty">Click a highlighted spike in the window timeline to inspect its winning cycle, raw score, and the timestamp/age of each leg.</div>
        </div>
      </div>
    </div>
  </div>
  <div id="tooltip" class="tooltip hidden"></div>

  <script id="explorer-data" type="application/json">{json.dumps(payload)}</script>
  <script>
    const payload = JSON.parse(document.getElementById("explorer-data").textContent);
    const summary = payload.summary;
    const timelinePoints = payload.timeline_points;
    const topPoints = payload.top_points;
    const tooltip = document.getElementById("tooltip");
    const fmt = (value, digits = 6) => Number(value).toFixed(digits);
    const fmtScaled = (value, digits = 2) => (Number(value) * 1e5).toFixed(digits);

    document.getElementById("datasetRange").textContent = `${{summary.start}} -> ${{summary.end}}`;
    document.getElementById("stepSeconds").textContent = `${{summary.step_seconds}}s`;
    document.getElementById("pointCount").textContent = summary.point_count;
    document.getElementById("meanFriction").textContent = fmt(summary.mean_friction_score);
    document.getElementById("minFriction").textContent = fmt(summary.min_friction_score);

    const topPointByTime = new Map(topPoints.map((point) => [point.analysis_time, point]));
    const sortedTimeline = [...timelinePoints].sort(
      (a, b) => new Date(a.analysis_time).getTime() - new Date(b.analysis_time).getTime()
    );

    const overviewBuckets = buildOverviewBuckets(sortedTimeline);
    const startSlider = document.getElementById("startSlider");
    const endSlider = document.getElementById("endSlider");

    const defaultWindowMinutes = 24 * 60;
    const defaultWindowPoints = Math.min(
      Math.max(Math.floor(defaultWindowMinutes * 60 / summary.step_seconds), 60),
      Math.max(sortedTimeline.length - 1, 1)
    );
    startSlider.max = Math.max(sortedTimeline.length - 2, 0);
    endSlider.max = Math.max(sortedTimeline.length - 1, 0);
    startSlider.value = 0;
    endSlider.value = Math.min(defaultWindowPoints, Math.max(sortedTimeline.length - 1, 0));

    startSlider.addEventListener("input", () => syncAndRender("start"));
    endSlider.addEventListener("input", () => syncAndRender("end"));

    function buildOverviewBuckets(points) {{
      const buckets = [];
      const byHour = new Map();

      points.forEach((point) => {{
        const time = new Date(point.analysis_time);
        const bucketTime = new Date(time);
        bucketTime.setUTCMinutes(0, 0, 0);
        const key = bucketTime.toISOString();
        const current = byHour.get(key);
        if (!current || point.friction_score < current.friction_score) {{
          byHour.set(key, {{
            analysis_time: key,
            friction_score: point.friction_score,
          }});
        }}
      }});

      Array.from(byHour.values())
        .sort((a, b) => new Date(a.analysis_time).getTime() - new Date(b.analysis_time).getTime())
        .forEach((point) => buckets.push(point));

      return buckets;
    }}

    function syncAndRender(source = "") {{
      let startIndex = Number(startSlider.value);
      let endIndex = Number(endSlider.value);

      if (startIndex >= endIndex) {{
        if (source === "start") {{
          startIndex = Math.max(0, endIndex - 1);
          startSlider.value = startIndex;
        }} else {{
          endIndex = Math.min(sortedTimeline.length - 1, startIndex + 1);
          endSlider.value = endIndex;
        }}
      }}

      document.getElementById("startReadout").textContent = sortedTimeline[startIndex].analysis_time;
      document.getElementById("endReadout").textContent = sortedTimeline[endIndex].analysis_time;

      drawOverview(startIndex, endIndex);
      drawWindowTimeline(startIndex, endIndex);
    }}

    function drawOverview(startIndex, endIndex) {{
      const svg = document.getElementById("overviewTimeline");
      const width = 1200;
      const height = 180;
      const pad = {{ left: 72, right: 24, top: 18, bottom: 30 }};
      const innerW = width - pad.left - pad.right;
      const innerH = height - pad.top - pad.bottom;
      const scores = overviewBuckets.map((point) => point.friction_score);
      const minY = Math.min(...scores);
      const maxY = Math.max(...scores);
      const ySpan = maxY - minY || 1;
      const firstTime = new Date(overviewBuckets[0].analysis_time).getTime();
      const lastTime = new Date(overviewBuckets[overviewBuckets.length - 1].analysis_time).getTime();
      const xSpan = Math.max(lastTime - firstTime, 1);

      const pathParts = [];
      let pointMarkup = "";
      overviewBuckets.forEach((point, index) => {{
        const x = pad.left + ((new Date(point.analysis_time).getTime() - firstTime) / xSpan) * innerW;
        const y = pad.top + ((maxY - point.friction_score) / ySpan) * innerH;
        pathParts.push(`${{index === 0 ? "M" : "L"}}${{x}},${{y}}`);
        pointMarkup += `<circle class="navigator-point" cx="${{x}}" cy="${{y}}" r="2.2"></circle>`;
      }});

      const globalFirst = new Date(sortedTimeline[0].analysis_time).getTime();
      const globalLast = new Date(sortedTimeline[sortedTimeline.length - 1].analysis_time).getTime();
      const globalSpan = Math.max(globalLast - globalFirst, 1);
      const startTime = new Date(sortedTimeline[startIndex].analysis_time).getTime();
      const endTime = new Date(sortedTimeline[endIndex].analysis_time).getTime();
      const x1 = pad.left + ((startTime - globalFirst) / globalSpan) * innerW;
      const x2 = pad.left + ((endTime - globalFirst) / globalSpan) * innerW;

      svg.innerHTML = `
        <line class="axis" x1="${{pad.left}}" y1="${{height - pad.bottom}}" x2="${{width - pad.right}}" y2="${{height - pad.bottom}}"></line>
        <line class="axis" x1="${{pad.left}}" y1="${{pad.top}}" x2="${{pad.left}}" y2="${{height - pad.bottom}}"></line>
        <path class="overview-line" d="${{pathParts.join(" ")}}"></path>
        ${{pointMarkup}}
        <rect class="window-overlay" x="${{x1}}" y="${{pad.top}}" width="${{Math.max(x2 - x1, 2)}}" height="${{innerH}}"></rect>
      `;
    }}

    function drawWindowTimeline(startIndex, endIndex) {{
      const svg = document.getElementById("mainTimeline");
      const width = 1200;
      const height = 420;
      const pad = {{ left: 72, right: 24, top: 26, bottom: 42 }};
      const innerW = width - pad.left - pad.right;
      const innerH = height - pad.top - pad.bottom;
      const visible = sortedTimeline.slice(startIndex, endIndex + 1);
      const scores = visible.map((point) => point.friction_score);
      const minY = Math.min(...scores);
      const maxY = Math.max(...scores);
      const ySpan = maxY - minY || 1;
      const firstTime = new Date(visible[0].analysis_time).getTime();
      const lastTime = new Date(visible[visible.length - 1].analysis_time).getTime();
      const xSpan = Math.max(lastTime - firstTime, 1);

      const xTickCount = 6;
      const yTickCount = 5;
      let xTickMarkup = "";
      let yTickMarkup = "";
      const pathParts = [];
      let pointMarkup = "";

      visible.forEach((point, index) => {{
        const timeValue = new Date(point.analysis_time).getTime();
        const x = pad.left + ((timeValue - firstTime) / xSpan) * innerW;
        const y = pad.top + ((maxY - point.friction_score) / ySpan) * innerH;
        pathParts.push(`${{index === 0 ? "M" : "L"}}${{x}},${{y}}`);
        const top = topPointByTime.get(point.analysis_time);
        const cssClass = top ? "timeline-point top" : "timeline-point";
        const radius = top ? 4.6 : 2.3;
        pointMarkup += `<circle class="${{cssClass}}" data-time="${{point.analysis_time}}" cx="${{x}}" cy="${{y}}" r="${{radius}}"></circle>`;
      }});

      for (let i = 0; i < xTickCount; i += 1) {{
        const ratio = i / (xTickCount - 1);
        const x = pad.left + ratio * innerW;
        const timestamp = new Date(firstTime + ratio * xSpan);
        const label = timestamp.toISOString().slice(5, 16).replace("T", " ");
        xTickMarkup += `
          <line class="axis" x1="${{x}}" y1="${{height - pad.bottom}}" x2="${{x}}" y2="${{height - pad.bottom + 6}}"></line>
          <text x="${{x - 24}}" y="${{height - pad.bottom + 20}}" font-size="11" fill="#5c6870">${{label}}</text>
        `;
      }}

      for (let i = 0; i < yTickCount; i += 1) {{
        const ratio = i / (yTickCount - 1);
        const value = maxY - ratio * ySpan;
        const y = pad.top + ratio * innerH;
        yTickMarkup += `
          <line class="grid-line" x1="${{pad.left}}" y1="${{y}}" x2="${{width - pad.right}}" y2="${{y}}"></line>
          <line class="axis" x1="${{pad.left - 6}}" y1="${{y}}" x2="${{pad.left}}" y2="${{y}}"></line>
          <text x="${{pad.left - 64}}" y="${{y + 4}}" font-size="11" fill="#5c6870">${{fmtScaled(value)}}</text>
        `;
      }}

      svg.innerHTML = `
        <line class="axis" x1="${{pad.left}}" y1="${{height - pad.bottom}}" x2="${{width - pad.right}}" y2="${{height - pad.bottom}}"></line>
        <line class="axis" x1="${{pad.left}}" y1="${{pad.top}}" x2="${{pad.left}}" y2="${{height - pad.bottom}}"></line>
        ${{yTickMarkup}}
        ${{xTickMarkup}}
        <path class="timeline-line" d="${{pathParts.join(" ")}}"></path>
        ${{pointMarkup}}
        <text x="${{pad.left}}" y="${{pad.top - 8}}" font-size="12" fill="#5c6870">window max: ${{fmtScaled(maxY)}} ×10^-5</text>
        <text x="${{pad.left}}" y="${{height - 10}}" font-size="12" fill="#5c6870">window min: ${{fmtScaled(minY)}} ×10^-5</text>
      `;

      svg.querySelectorAll(".timeline-point").forEach((node) => {{
        node.addEventListener("mouseenter", (event) => {{
          const time = node.dataset.time;
          const point = topPointByTime.get(time) || sortedTimeline.find((item) => item.analysis_time === time);
          tooltip.innerHTML = buildTooltipHtml(point, Boolean(topPointByTime.get(time)));
          tooltip.classList.remove("hidden");
          moveTooltip(event);
        }});
        node.addEventListener("mousemove", (event) => {{
          moveTooltip(event);
        }});
        node.addEventListener("mouseleave", () => {{
          tooltip.classList.add("hidden");
        }});
        node.addEventListener("click", () => {{
          const time = node.dataset.time;
          const point = topPointByTime.get(time);
          if (point) {{
            renderDetail(point);
          }}
        }});
      }});
    }}

    function moveTooltip(event) {{
      tooltip.style.left = `${{event.clientX + 14}}px`;
      tooltip.style.top = `${{event.clientY + 14}}px`;
    }}

    function buildTooltipHtml(point, isTopPoint) {{
      if (!isTopPoint) {{
        return `
          <div><strong>analysis time</strong>: ${{point.analysis_time}}</div>
          <div><strong>friction</strong>: ${{fmt(point.friction_score)}}</div>
          <div><strong>type</strong>: regular replay point</div>
        `;
      }}

      const legs = point.leg_details.map((leg) => `
        <div>
          <strong>${{leg.edge}}</strong> via ${{leg.source_instrument}} (${{leg.direction}})
          <br>
          tick: ${{leg.timestamp}}
          <br>
          age: ${{Number(leg.age_seconds).toFixed(1)}}s
        </div>
      `).join('<hr style="border:none;border-top:1px solid #e6dfd3;margin:8px 0;">');

      return `
        <div><strong>analysis time</strong>: ${{point.analysis_time}}</div>
        <div><strong>friction</strong>: ${{fmt(point.friction_score)}}</div>
        <div><strong>winning cycle</strong>: ${{point.winning_cycle_path}}</div>
        <div><strong>raw cycle score</strong>: ${{fmt(point.winning_cycle_raw_score)}}</div>
        <div><strong>total cycles</strong>: ${{point.num_cycles}}</div>
        <hr style="border:none;border-top:1px solid #e6dfd3;margin:8px 0;">
        ${{legs}}
      `;
    }}

    function renderDetail(point) {{
      const legs = point.leg_details.map((leg, index) => `
        <div class="detail-block">
          <div class="detail-key">Leg ${{index + 1}}</div>
          <div class="detail-value">${{leg.edge}}</div>
          <div>Instrument: <strong>${{leg.source_instrument}}</strong></div>
          <div>Direction: <strong>${{leg.direction}}</strong></div>
          <div>Tick time: <strong>${{leg.timestamp}}</strong></div>
          <div>Age at analysis time: <strong>${{Number(leg.age_seconds).toFixed(1)}}s</strong></div>
        </div>
      `).join("");

      document.getElementById("detailContent").innerHTML = `
        <div class="detail-block">
          <div class="detail-key">Analysis Time</div>
          <div class="detail-value">${{point.analysis_time}}</div>
        </div>
        <div class="detail-block">
          <div class="detail-key">Winning Cycle</div>
          <div class="detail-value">${{point.winning_cycle_path}}</div>
          <div>Friction: <strong>${{fmt(point.friction_score)}}</strong></div>
          <div>Raw cycle score: <strong>${{fmt(point.winning_cycle_raw_score)}}</strong></div>
          <div>Total cycles at this time: <strong>${{point.num_cycles}}</strong></div>
        </div>
        ${{legs}}
      `;
    }}

    syncAndRender();
  </script>
</body>
</html>
"""

    output_path.write_text(html, encoding="utf-8")


def write_temporal_pattern_report(
    *,
    dataset_name: str,
    summary,
    output_path: Path,
) -> None:
    output_path.parent.mkdir(parents=True, exist_ok=True)

    payload = {
        "dataset_name": dataset_name,
        "point_count": summary.point_count,
        "severe_threshold": summary.severe_threshold,
        "strongest_cell": {
            "weekday_index": summary.strongest_cell.weekday_index,
            "hour": summary.strongest_cell.hour,
            "count": summary.strongest_cell.count,
            "mean_friction": summary.strongest_cell.mean_friction,
            "min_friction": summary.strongest_cell.min_friction,
            "p05_friction": summary.strongest_cell.p05_friction,
            "severe_share": summary.strongest_cell.severe_share,
        },
        "weakest_cell": {
            "weekday_index": summary.weakest_cell.weekday_index,
            "hour": summary.weakest_cell.hour,
            "count": summary.weakest_cell.count,
            "mean_friction": summary.weakest_cell.mean_friction,
            "min_friction": summary.weakest_cell.min_friction,
            "p05_friction": summary.weakest_cell.p05_friction,
            "severe_share": summary.weakest_cell.severe_share,
        },
        "cells": [
            {
                "weekday_index": cell.weekday_index,
                "hour": cell.hour,
                "count": cell.count,
                "mean_friction": cell.mean_friction,
                "min_friction": cell.min_friction,
                "p05_friction": cell.p05_friction,
                "severe_share": cell.severe_share,
            }
            for cell in summary.cells
        ],
    }

    html = f"""<!DOCTYPE html>
<html lang="en">
<head>
  <meta charset="utf-8">
  <title>FrictionGraph Temporal Pattern</title>
  <style>
    :root {{
      --bg: #f7f1e7;
      --panel: rgba(255, 253, 248, 0.94);
      --ink: #23313a;
      --muted: #5c6870;
      --line: #d8cbb8;
      --accent: #0f8b8d;
      --deep: #c75b3b;
      --light: #f2efe8;
    }}
    * {{ box-sizing: border-box; }}
    body {{
      margin: 0;
      background: linear-gradient(180deg, #fbf7ef 0%, #f7f1e7 100%);
      color: var(--ink);
      font-family: Georgia, "Times New Roman", serif;
    }}
    .wrap {{
      width: min(1400px, calc(100vw - 32px));
      margin: 20px auto 36px;
    }}
    h1 {{
      margin: 0;
      font-size: 54px;
      letter-spacing: -0.03em;
      line-height: 1;
    }}
    .sub {{
      margin: 8px 0 0;
      color: var(--muted);
      font-size: 16px;
      max-width: 980px;
    }}
    .grid {{
      display: grid;
      grid-template-columns: repeat(5, minmax(0, 1fr));
      gap: 14px;
      margin-top: 22px;
    }}
    .card, .panel {{
      background: var(--panel);
      border: 1px solid var(--line);
      border-radius: 24px;
      box-shadow: 0 10px 28px rgba(37, 29, 22, 0.08);
    }}
    .card {{
      padding: 16px 18px;
    }}
    .label {{
      color: var(--muted);
      font-size: 12px;
      letter-spacing: 0.08em;
      text-transform: uppercase;
    }}
    .value {{
      margin-top: 8px;
      font-size: 19px;
      font-weight: 700;
      line-height: 1.2;
      word-break: break-word;
    }}
    .panel {{
      margin-top: 18px;
      padding: 20px 22px;
    }}
    .panel h2 {{
      margin: 0 0 14px;
      font-size: 28px;
      line-height: 1.05;
    }}
    .layout {{
      display: grid;
      grid-template-columns: minmax(0, 1fr) 320px;
      gap: 18px;
      align-items: start;
    }}
    .detail-panel {{
      padding: 16px 18px;
      border: 1px solid var(--line);
      border-radius: 18px;
      background: rgba(251, 247, 239, 0.92);
      min-height: 240px;
    }}
    .detail-title {{
      margin: 0 0 8px;
      font-size: 18px;
    }}
    .detail-block {{
      margin-top: 12px;
      padding-top: 12px;
      border-top: 1px solid var(--line);
      font-size: 13px;
      line-height: 1.45;
    }}
    .detail-block:first-of-type {{
      margin-top: 0;
      padding-top: 0;
      border-top: none;
    }}
    .detail-key {{
      color: var(--muted);
      font-size: 11px;
      letter-spacing: 0.08em;
      text-transform: uppercase;
    }}
    .detail-value {{
      margin-top: 4px;
      font-size: 15px;
      font-weight: 700;
    }}
    svg {{
      width: 100%;
      display: block;
    }}
    .cell {{
      stroke: #f5f1ea;
      stroke-width: 1.5;
    }}
    .axis-label {{
      fill: #5c6870;
      font-size: 12px;
    }}
    .tooltip {{
      position: fixed;
      z-index: 1000;
      max-width: 320px;
      padding: 10px 12px;
      border: 1px solid var(--line);
      border-radius: 12px;
      background: rgba(255, 253, 248, 0.98);
      color: var(--ink);
      box-shadow: 0 10px 24px rgba(37, 29, 22, 0.16);
      font-size: 12px;
      line-height: 1.45;
      pointer-events: none;
      white-space: normal;
    }}
    .tooltip.hidden {{
      display: none;
    }}
    .legend {{
      display: flex;
      justify-content: space-between;
      color: var(--muted);
      font-size: 12px;
      margin-top: 10px;
    }}
    @media (max-width: 1100px) {{
      .grid {{
        grid-template-columns: repeat(2, minmax(0, 1fr));
      }}
      .layout {{
        grid-template-columns: 1fr;
      }}
    }}
  </style>
</head>
<body>
  <div class="wrap">
    <h1>FrictionGraph Time-Of-Week Pattern</h1>
    <p class="sub">This report checks whether the strongest regularity in the six-month scan is driven by time-of-week structure. All cells are aggregated in UTC from the full minute-level replay timeline.</p>

    <div class="grid">
      <div class="card"><div class="label">Dataset</div><div class="value">{dataset_name}</div></div>
      <div class="card"><div class="label">Points Used</div><div class="value">{summary.point_count}</div></div>
      <div class="card"><div class="label">Severe Threshold</div><div class="value">{summary.severe_threshold:.6f}</div></div>
      <div class="card"><div class="label">Strongest Cell</div><div class="value">{"Mon Tue Wed Thu Fri Sat Sun".split()[summary.strongest_cell.weekday_index]} {summary.strongest_cell.hour:02d}:00 UTC</div></div>
      <div class="card"><div class="label">Weakest Cell</div><div class="value">{"Mon Tue Wed Thu Fri Sat Sun".split()[summary.weakest_cell.weekday_index]} {summary.weakest_cell.hour:02d}:00 UTC</div></div>
    </div>

    <div class="panel">
      <h2>Mean Friction Heatmap</h2>
      <div class="layout">
        <div>
          <svg id="meanHeatmap" viewBox="0 0 1200 470" preserveAspectRatio="none"></svg>
          <div class="legend">
            <span>less negative / weaker friction</span>
            <span>more negative / stronger friction</span>
          </div>
        </div>
        <div class="detail-panel">
          <h3 class="detail-title">Cell Detail</h3>
          <div id="detailContent">Hover or click a cell to inspect its weekday-hour statistics.</div>
        </div>
      </div>
    </div>
  </div>
  <div id="tooltip" class="tooltip hidden"></div>

  <script id="pattern-data" type="application/json">{json.dumps(payload)}</script>
  <script>
    const payload = JSON.parse(document.getElementById("pattern-data").textContent);
    const cells = payload.cells;
    const tooltip = document.getElementById("tooltip");
    const weekdayLabels = ["Mon", "Tue", "Wed", "Thu", "Fri", "Sat", "Sun"];
    const detailContent = document.getElementById("detailContent");

    function fmt(value, digits = 6) {{
      return Number(value).toFixed(digits);
    }}

    function colorFor(value, minValue, maxValue) {{
      const span = maxValue - minValue || 1;
      const ratio = (value - minValue) / span;
      const hue = 32 - ratio * 22;
      const saturation = 56 + ratio * 20;
      const lightness = 93 - ratio * 48;
      return `hsl(${{hue}}, ${{saturation}}%, ${{lightness}}%)`;
    }}

    function renderDetail(cell) {{
      detailContent.innerHTML = `
        <div class="detail-block">
          <div class="detail-key">Cell</div>
          <div class="detail-value">${{weekdayLabels[cell.weekday_index]}} ${{String(cell.hour).padStart(2, "0")}}:00 UTC</div>
        </div>
        <div class="detail-block">
          <div class="detail-key">Samples</div>
          <div class="detail-value">${{cell.count}}</div>
        </div>
        <div class="detail-block">
          <div class="detail-key">Mean Friction</div>
          <div class="detail-value">${{fmt(cell.mean_friction)}}</div>
        </div>
        <div class="detail-block">
          <div class="detail-key">Deepest Friction</div>
          <div class="detail-value">${{fmt(cell.min_friction)}}</div>
        </div>
        <div class="detail-block">
          <div class="detail-key">P05 Friction</div>
          <div class="detail-value">${{fmt(cell.p05_friction)}}</div>
        </div>
        <div class="detail-block">
          <div class="detail-key">Severe Share</div>
          <div class="detail-value">${{(cell.severe_share * 100).toFixed(1)}}%</div>
        </div>
      `;
    }}

    function moveTooltip(event) {{
      tooltip.style.left = `${{event.clientX + 14}}px`;
      tooltip.style.top = `${{event.clientY + 14}}px`;
    }}

    function buildTooltip(cell) {{
      return `
        <div><strong>${{weekdayLabels[cell.weekday_index]}} ${{String(cell.hour).padStart(2, "0")}}:00 UTC</strong></div>
        <div>mean friction: ${{fmt(cell.mean_friction)}}</div>
        <div>deepest friction: ${{fmt(cell.min_friction)}}</div>
        <div>p05 friction: ${{fmt(cell.p05_friction)}}</div>
        <div>severe share: ${{(cell.severe_share * 100).toFixed(1)}}%</div>
        <div>samples: ${{cell.count}}</div>
      `;
    }}

    function renderHeatmap() {{
      const svg = document.getElementById("meanHeatmap");
      const width = 1200;
      const height = 470;
      const pad = {{ left: 82, right: 24, top: 24, bottom: 52 }};
      const innerW = width - pad.left - pad.right;
      const innerH = height - pad.top - pad.bottom;
      const cols = 24;
      const rows = 7;
      const cellW = innerW / cols;
      const cellH = innerH / rows;
      const minValue = Math.min(...cells.map(cell => cell.mean_friction));
      const maxValue = Math.max(...cells.map(cell => cell.mean_friction));
      let markup = "";

      for (let row = 0; row < rows; row += 1) {{
        const labelY = pad.top + row * cellH + cellH / 2 + 4;
        markup += `<text class="axis-label" x="${{pad.left - 42}}" y="${{labelY}}">${{weekdayLabels[row]}}</text>`;
      }}

      for (let col = 0; col < cols; col += 1) {{
        const labelX = pad.left + col * cellW + cellW / 2 - 12;
        markup += `<text class="axis-label" x="${{labelX}}" y="${{height - 18}}">${{String(col).padStart(2, "0")}}</text>`;
      }}

      cells.forEach((cell) => {{
        const x = pad.left + cell.hour * cellW;
        const y = pad.top + cell.weekday_index * cellH;
        const fill = colorFor(cell.mean_friction, minValue, maxValue);
        markup += `<rect class="cell" data-weekday="${{cell.weekday_index}}" data-hour="${{cell.hour}}" x="${{x}}" y="${{y}}" width="${{cellW}}" height="${{cellH}}" fill="${{fill}}"></rect>`;
      }});

      svg.innerHTML = markup;

      svg.querySelectorAll(".cell").forEach((node) => {{
        node.addEventListener("mouseenter", (event) => {{
          const weekdayIndex = Number(node.dataset.weekday);
          const hour = Number(node.dataset.hour);
          const cell = cells.find((item) => item.weekday_index === weekdayIndex && item.hour === hour);
          if (!cell) return;
          tooltip.innerHTML = buildTooltip(cell);
          tooltip.classList.remove("hidden");
          moveTooltip(event);
        }});
        node.addEventListener("mousemove", (event) => {{
          moveTooltip(event);
        }});
        node.addEventListener("mouseleave", () => {{
          tooltip.classList.add("hidden");
        }});
        node.addEventListener("click", () => {{
          const weekdayIndex = Number(node.dataset.weekday);
          const hour = Number(node.dataset.hour);
          const cell = cells.find((item) => item.weekday_index === weekdayIndex && item.hour === hour);
          if (cell) renderDetail(cell);
        }});
      }});
    }}

    renderHeatmap();
    renderDetail(payload.strongest_cell);
  </script>
</body>
</html>
"""

    output_path.write_text(html, encoding="utf-8")


def write_weekly_friction_explorer_report(
    *,
    dataset_name: str,
    summary,
    timeline_points,
    top_points,
    output_path: Path,
) -> None:
    output_path.parent.mkdir(parents=True, exist_ok=True)

    payload = {
        "dataset_name": dataset_name,
        "summary": None
        if summary is None
        else {
            "point_count": summary.point_count,
            "mean_friction_score": summary.mean_friction_score,
            "min_friction_score": summary.min_friction_score,
            "max_friction_score": summary.max_friction_score,
            "start": summary.start.isoformat(),
            "end": summary.end.isoformat(),
            "step_seconds": summary.step_seconds,
        },
        "timeline_points": [
            {
                "analysis_time": point.analysis_time.isoformat(),
                "friction_score": point.friction_score,
                "winning_cycle_path": point.winning_cycle_path,
                "winning_cycle_raw_score": point.winning_cycle_raw_score,
                "num_cycles": point.num_cycles,
            }
            for point in timeline_points
        ],
        "top_points": [
            {
                "analysis_time": point.analysis_time.isoformat(),
                "friction_score": point.friction_score,
                "raw_min_score": point.raw_min_score,
                "raw_max_score": point.raw_max_score,
                "num_cycles": point.num_cycles,
                "winning_cycle_path": point.winning_cycle_path,
                "winning_cycle_raw_score": point.winning_cycle_raw_score,
                "leg_details": point.leg_details,
            }
            for point in top_points
        ],
    }

    html = f"""<!DOCTYPE html>
<html lang="en">
<head>
  <meta charset="utf-8">
  <title>FrictionGraph Weekly Explorer</title>
  <style>
    :root {{
      --bg: #f7f1e7;
      --panel: rgba(255,253,248,0.94);
      --ink: #23313a;
      --muted: #5c6870;
      --line: #d8cbb8;
      --accent: #0f8b8d;
      --spike: #c76b29;
      --grid: rgba(157,149,136,0.22);
    }}
    * {{ box-sizing: border-box; }}
    body {{
      margin: 0;
      background: linear-gradient(180deg, #fbf7ef 0%, #f7f1e7 100%);
      color: var(--ink);
      font-family: Georgia, "Times New Roman", serif;
    }}
    .wrap {{
      width: min(1440px, calc(100vw - 32px));
      margin: 20px auto 36px;
    }}
    h1 {{
      margin: 0;
      font-size: 54px;
      line-height: 1;
      letter-spacing: -0.03em;
    }}
    .sub {{
      margin: 8px 0 0;
      color: var(--muted);
      font-size: 16px;
      max-width: 980px;
    }}
    .grid {{
      display: grid;
      grid-template-columns: repeat(5, minmax(0, 1fr));
      gap: 14px;
      margin-top: 22px;
    }}
    .card, .panel {{
      background: var(--panel);
      border: 1px solid var(--line);
      border-radius: 24px;
      box-shadow: 0 10px 28px rgba(37,29,22,0.08);
    }}
    .card {{ padding: 16px 18px; }}
    .label {{
      color: var(--muted);
      font-size: 12px;
      letter-spacing: 0.08em;
      text-transform: uppercase;
    }}
    .value {{
      margin-top: 8px;
      font-size: 19px;
      font-weight: 700;
      line-height: 1.2;
      word-break: break-word;
    }}
    .panel {{
      margin-top: 18px;
      padding: 20px 22px;
    }}
    .panel-head {{
      display: flex;
      justify-content: space-between;
      gap: 16px;
      align-items: flex-start;
    }}
    .panel h2 {{
      margin: 0 0 14px;
      font-size: 28px;
      line-height: 1.05;
    }}
    .panel-meta {{
      color: var(--muted);
      font-size: 14px;
      line-height: 1.45;
      max-width: 560px;
    }}
    .layout {{
      display: grid;
      grid-template-columns: minmax(0, 1fr) 340px;
      gap: 18px;
      align-items: start;
    }}
    .detail-panel {{
      padding: 16px 18px;
      border: 1px solid var(--line);
      border-radius: 18px;
      background: rgba(251,247,239,0.92);
      min-height: 240px;
    }}
    .detail-panel h3 {{ margin: 0 0 10px; font-size: 18px; }}
    .detail-empty {{ color: var(--muted); font-size: 14px; line-height: 1.5; }}
    .detail-block {{
      margin-top: 12px;
      padding-top: 12px;
      border-top: 1px solid var(--line);
      font-size: 13px;
      line-height: 1.45;
    }}
    .detail-block:first-of-type {{ margin-top: 0; padding-top: 0; border-top: none; }}
    .detail-key {{
      color: var(--muted);
      font-size: 11px;
      letter-spacing: 0.08em;
      text-transform: uppercase;
    }}
    .detail-value {{
      margin-top: 4px;
      font-size: 14px;
      font-weight: 700;
      word-break: break-word;
    }}
    svg {{ width: 100%; display: block; }}
    .axis {{ stroke: #9d9588; stroke-width: 1; }}
    .grid-line {{ stroke: var(--grid); stroke-width: 1; }}
    .overview-line, .week-line {{ fill: none; stroke: var(--accent); stroke-width: 1.5; }}
    .timeline-point {{ fill: var(--accent); opacity: 0.72; }}
    .timeline-point.top {{ fill: var(--spike); stroke: #fff7ef; stroke-width: 1.1; opacity: 1; }}
    .navigator-point {{ fill: var(--accent); opacity: 0.55; }}
    .window-overlay {{ fill: rgba(199,107,41,0.14); stroke: rgba(199,107,41,0.92); stroke-width: 2; }}
    .slider-grid {{
      display: grid;
      grid-template-columns: 1fr 1fr;
      gap: 16px;
      margin-top: 12px;
    }}
    .slider-label {{
      color: var(--muted);
      font-size: 12px;
      letter-spacing: 0.08em;
      text-transform: uppercase;
      margin-bottom: 6px;
    }}
    .slider-readout {{
      color: var(--ink);
      font-size: 13px;
      margin-top: 6px;
    }}
    input[type="range"] {{ width: 100%; }}
    .note {{
      margin-top: 10px;
      color: var(--muted);
      font-size: 14px;
      line-height: 1.45;
    }}
    .tooltip {{
      position: fixed;
      z-index: 1000;
      max-width: 320px;
      padding: 10px 12px;
      border: 1px solid var(--line);
      border-radius: 12px;
      background: rgba(255,253,248,0.98);
      color: var(--ink);
      box-shadow: 0 10px 24px rgba(37,29,22,0.16);
      font-size: 12px;
      line-height: 1.45;
      pointer-events: none;
      white-space: normal;
    }}
    .tooltip.hidden {{ display: none; }}
    @media (max-width: 1100px) {{
      .grid {{ grid-template-columns: repeat(2, minmax(0, 1fr)); }}
      .layout {{ grid-template-columns: 1fr; }}
    }}
  </style>
</head>
<body>
  <div class="wrap">
    <h1>FrictionGraph Weekly Explorer</h1>
    <p class="sub">A three-layer view for personal-site storytelling: macro overview, selected week context, and per-point chain detail. This version focuses on week-scale browsing so daily structural friction and smaller intraday residual spikes are easier to compare.</p>

    <div class="grid">
      <div class="card"><div class="label">Dataset Range</div><div class="value" style="font-size:18px" id="datasetRange"></div></div>
      <div class="card"><div class="label">Replay Step</div><div class="value" id="stepSeconds"></div></div>
      <div class="card"><div class="label">Points</div><div class="value" id="pointCount"></div></div>
      <div class="card"><div class="label">Mean Friction</div><div class="value" id="meanFriction"></div></div>
      <div class="card"><div class="label">Deepest Spike</div><div class="value" id="minFriction"></div></div>
    </div>

    <div class="panel">
      <div class="panel-head">
        <h2>Overview</h2>
        <div class="panel-meta">This layer compresses the full minute-level timeline into daily worst-case friction so you can position the selected week in the broader six-month regime.</div>
      </div>
      <svg id="overviewTimeline" viewBox="0 0 1200 180" preserveAspectRatio="none"></svg>
      <div class="slider-grid">
        <div>
          <div class="slider-label">Week Start</div>
          <input id="weekStartSlider" type="range" min="0" max="0" value="0">
          <div class="slider-readout" id="weekStartReadout"></div>
        </div>
        <div>
          <div class="slider-label">Week End</div>
          <div class="slider-readout" id="weekEndReadout"></div>
        </div>
      </div>
      <div class="note">The selected window is fixed to one week. Move the week-start slider to shift the highlighted window across the six-month dataset.</div>
    </div>

    <div class="panel">
      <div class="panel-head">
        <h2>Selected Week</h2>
        <div class="panel-meta">This middle layer shows one full week at minute resolution. Orange points are ranked top spikes. Hover any point to see its winning chain; click a highlighted spike to pin full chain detail.</div>
      </div>
      <div class="layout">
        <div>
          <svg id="weekTimeline" viewBox="0 0 1200 420" preserveAspectRatio="none"></svg>
          <div class="note">This is the view where smaller spikes between the regular structural drops should become easier to inspect.</div>
        </div>
        <div class="detail-panel">
          <h3>Point Detail</h3>
          <div id="detailContent" class="detail-empty">Click a highlighted spike in the selected week to inspect its winning cycle, raw score, and the timestamp/age of each leg.</div>
        </div>
      </div>
    </div>
  </div>
  <div id="tooltip" class="tooltip hidden"></div>

  <script id="weekly-data" type="application/json">{json.dumps(payload)}</script>
  <script>
    const payload = JSON.parse(document.getElementById("weekly-data").textContent);
    const summary = payload.summary;
    const timelinePoints = payload.timeline_points;
    const topPoints = payload.top_points;
    const tooltip = document.getElementById("tooltip");
    const topPointByTime = new Map(topPoints.map((point) => [point.analysis_time, point]));
    const sortedTimeline = [...timelinePoints].sort(
      (a, b) => new Date(a.analysis_time).getTime() - new Date(b.analysis_time).getTime()
    );

    function fmt(value, digits = 6) {{
      return Number(value).toFixed(digits);
    }}

    function fmtScaled(value, digits = 2) {{
      return (Number(value) * 1e5).toFixed(digits);
    }}

    document.getElementById("datasetRange").textContent = `${{summary.start}} -> ${{summary.end}}`;
    document.getElementById("stepSeconds").textContent = `${{summary.step_seconds}}s`;
    document.getElementById("pointCount").textContent = summary.point_count;
    document.getElementById("meanFriction").textContent = fmt(summary.mean_friction_score);
    document.getElementById("minFriction").textContent = fmt(summary.min_friction_score);

    const weekPointCount = Math.max(Math.floor((7 * 24 * 3600) / summary.step_seconds), 1);
    const weekStartSlider = document.getElementById("weekStartSlider");
    weekStartSlider.max = Math.max(sortedTimeline.length - weekPointCount - 1, 0);
    weekStartSlider.value = 0;

    const overviewBuckets = buildDailyOverview(sortedTimeline);
    weekStartSlider.addEventListener("input", syncAndRender);

    function buildDailyOverview(points) {{
      const byDay = new Map();
      points.forEach((point) => {{
        const dt = new Date(point.analysis_time);
        const key = dt.toISOString().slice(0, 10);
        const existing = byDay.get(key);
        if (!existing || point.friction_score < existing.friction_score) {{
          byDay.set(key, {{
            analysis_time: `${{key}}T00:00:00+00:00`,
            friction_score: point.friction_score,
          }});
        }}
      }});

      return Array.from(byDay.values()).sort(
        (a, b) => new Date(a.analysis_time).getTime() - new Date(b.analysis_time).getTime()
      );
    }}

    function syncAndRender() {{
      const startIndex = Number(weekStartSlider.value);
      const endIndex = Math.min(sortedTimeline.length - 1, startIndex + weekPointCount);
      document.getElementById("weekStartReadout").textContent = sortedTimeline[startIndex].analysis_time;
      document.getElementById("weekEndReadout").textContent = sortedTimeline[endIndex].analysis_time;
      drawOverview(startIndex, endIndex);
      drawWeekTimeline(startIndex, endIndex);
    }}

    function drawOverview(startIndex, endIndex) {{
      const svg = document.getElementById("overviewTimeline");
      const width = 1200;
      const height = 180;
      const pad = {{ left: 72, right: 24, top: 18, bottom: 30 }};
      const innerW = width - pad.left - pad.right;
      const innerH = height - pad.top - pad.bottom;
      const scores = overviewBuckets.map(point => point.friction_score);
      const minY = Math.min(...scores);
      const maxY = Math.max(...scores);
      const ySpan = maxY - minY || 1;
      const firstTime = new Date(overviewBuckets[0].analysis_time).getTime();
      const lastTime = new Date(overviewBuckets[overviewBuckets.length - 1].analysis_time).getTime();
      const xSpan = Math.max(lastTime - firstTime, 1);

      const pathParts = [];
      let pointMarkup = "";
      overviewBuckets.forEach((point, index) => {{
        const timeValue = new Date(point.analysis_time).getTime();
        const x = pad.left + ((timeValue - firstTime) / xSpan) * innerW;
        const y = pad.top + ((maxY - point.friction_score) / ySpan) * innerH;
        pathParts.push(`${{index === 0 ? "M" : "L"}}${{x}},${{y}}`);
        pointMarkup += `<circle class="navigator-point" cx="${{x}}" cy="${{y}}" r="2.2"></circle>`;
      }});

      const globalFirst = new Date(sortedTimeline[0].analysis_time).getTime();
      const globalLast = new Date(sortedTimeline[sortedTimeline.length - 1].analysis_time).getTime();
      const globalSpan = Math.max(globalLast - globalFirst, 1);
      const startTime = new Date(sortedTimeline[startIndex].analysis_time).getTime();
      const endTime = new Date(sortedTimeline[endIndex].analysis_time).getTime();
      const x1 = pad.left + ((startTime - globalFirst) / globalSpan) * innerW;
      const x2 = pad.left + ((endTime - globalFirst) / globalSpan) * innerW;

      svg.innerHTML = `
        <line class="axis" x1="${{pad.left}}" y1="${{height - pad.bottom}}" x2="${{width - pad.right}}" y2="${{height - pad.bottom}}"></line>
        <line class="axis" x1="${{pad.left}}" y1="${{pad.top}}" x2="${{pad.left}}" y2="${{height - pad.bottom}}"></line>
        <path class="overview-line" d="${{pathParts.join(" ")}}"></path>
        ${{pointMarkup}}
        <rect class="window-overlay" x="${{x1}}" y="${{pad.top}}" width="${{Math.max(x2 - x1, 2)}}" height="${{innerH}}"></rect>
      `;
    }}

    function drawWeekTimeline(startIndex, endIndex) {{
      const svg = document.getElementById("weekTimeline");
      const width = 1200;
      const height = 420;
      const pad = {{ left: 72, right: 24, top: 24, bottom: 42 }};
      const innerW = width - pad.left - pad.right;
      const innerH = height - pad.top - pad.bottom;
      const visible = sortedTimeline.slice(startIndex, endIndex + 1);
      const scores = visible.map(point => point.friction_score);
      const minY = Math.min(...scores);
      const maxY = Math.max(...scores);
      const ySpan = maxY - minY || 1;
      const firstTime = new Date(visible[0].analysis_time).getTime();
      const lastTime = new Date(visible[visible.length - 1].analysis_time).getTime();
      const xSpan = Math.max(lastTime - firstTime, 1);
      const xTickCount = 7;
      const yTickCount = 5;

      let xTickMarkup = "";
      let yTickMarkup = "";
      const pathParts = [];
      let pointMarkup = "";

      visible.forEach((point, index) => {{
        const timeValue = new Date(point.analysis_time).getTime();
        const x = pad.left + ((timeValue - firstTime) / xSpan) * innerW;
        const y = pad.top + ((maxY - point.friction_score) / ySpan) * innerH;
        pathParts.push(`${{index === 0 ? "M" : "L"}}${{x}},${{y}}`);
        const top = topPointByTime.get(point.analysis_time);
        const cssClass = top ? "timeline-point top" : "timeline-point";
        const radius = top ? 4.4 : 1.8;
        pointMarkup += `<circle class="${{cssClass}}" data-time="${{point.analysis_time}}" cx="${{x}}" cy="${{y}}" r="${{radius}}"></circle>`;
      }});

      for (let i = 0; i < xTickCount; i += 1) {{
        const ratio = i / (xTickCount - 1);
        const x = pad.left + ratio * innerW;
        const timestamp = new Date(firstTime + ratio * xSpan);
        const label = timestamp.toISOString().slice(5, 16).replace("T", " ");
        xTickMarkup += `
          <line class="axis" x1="${{x}}" y1="${{height - pad.bottom}}" x2="${{x}}" y2="${{height - pad.bottom + 6}}"></line>
          <text x="${{x - 24}}" y="${{height - pad.bottom + 20}}" font-size="11" fill="#5c6870">${{label}}</text>
        `;
      }}

      for (let i = 0; i < yTickCount; i += 1) {{
        const ratio = i / (yTickCount - 1);
        const value = maxY - ratio * ySpan;
        const y = pad.top + ratio * innerH;
        yTickMarkup += `
          <line class="grid-line" x1="${{pad.left}}" y1="${{y}}" x2="${{width - pad.right}}" y2="${{y}}"></line>
          <line class="axis" x1="${{pad.left - 6}}" y1="${{y}}" x2="${{pad.left}}" y2="${{y}}"></line>
          <text x="${{pad.left - 64}}" y="${{y + 4}}" font-size="11" fill="#5c6870">${{fmtScaled(value)}}</text>
        `;
      }}

      svg.innerHTML = `
        <line class="axis" x1="${{pad.left}}" y1="${{height - pad.bottom}}" x2="${{width - pad.right}}" y2="${{height - pad.bottom}}"></line>
        <line class="axis" x1="${{pad.left}}" y1="${{pad.top}}" x2="${{pad.left}}" y2="${{height - pad.bottom}}"></line>
        ${{yTickMarkup}}
        ${{xTickMarkup}}
        <path class="week-line" d="${{pathParts.join(" ")}}"></path>
        ${{pointMarkup}}
        <text x="${{pad.left}}" y="${{pad.top - 8}}" font-size="12" fill="#5c6870">window max: ${{fmtScaled(maxY)}} ×10^-5</text>
        <text x="${{pad.left}}" y="${{height - 10}}" font-size="12" fill="#5c6870">window min: ${{fmtScaled(minY)}} ×10^-5</text>
      `;

      svg.querySelectorAll(".timeline-point").forEach((node) => {{
        node.addEventListener("mouseenter", (event) => {{
          const time = node.dataset.time;
          const point = topPointByTime.get(time) || sortedTimeline.find((item) => item.analysis_time === time);
          tooltip.innerHTML = buildTooltipHtml(point, Boolean(topPointByTime.get(time)));
          tooltip.classList.remove("hidden");
          moveTooltip(event);
        }});
        node.addEventListener("mousemove", (event) => {{
          moveTooltip(event);
        }});
        node.addEventListener("mouseleave", () => {{
          tooltip.classList.add("hidden");
        }});
        node.addEventListener("click", () => {{
          const time = node.dataset.time;
          const point = topPointByTime.get(time);
          if (point) renderDetail(point);
        }});
      }});
    }}

    function moveTooltip(event) {{
      tooltip.style.left = `${{event.clientX + 14}}px`;
      tooltip.style.top = `${{event.clientY + 14}}px`;
    }}

    function buildTooltipHtml(point, isTopPoint) {{
      const chain = point.winning_cycle_path ? point.winning_cycle_path : "path unavailable";
      const rawScore = point.winning_cycle_raw_score == null ? "n/a" : fmt(point.winning_cycle_raw_score);
      const totalCycles = point.num_cycles == null ? "n/a" : point.num_cycles;

      if (!isTopPoint) {{
        return `
          <div><strong>analysis time</strong>: ${{point.analysis_time}}</div>
          <div><strong>friction</strong>: ${{fmt(point.friction_score)}}</div>
          <div><strong>winning cycle</strong>: ${{chain}}</div>
          <div><strong>raw cycle score</strong>: ${{rawScore}}</div>
          <div><strong>total cycles</strong>: ${{totalCycles}}</div>
        `;
      }}

      const legs = point.leg_details.map((leg) => `
        <div>
          <strong>${{leg.edge}}</strong> via ${{leg.source_instrument}} (${{leg.direction}})
          <br>
          tick: ${{leg.timestamp}}
          <br>
          age: ${{Number(leg.age_seconds).toFixed(1)}}s
        </div>
      `).join('<hr style="border:none;border-top:1px solid #e6dfd3;margin:8px 0;">');

      return `
        <div><strong>analysis time</strong>: ${{point.analysis_time}}</div>
        <div><strong>friction</strong>: ${{fmt(point.friction_score)}}</div>
        <div><strong>winning cycle</strong>: ${{point.winning_cycle_path}}</div>
        <div><strong>raw cycle score</strong>: ${{fmt(point.winning_cycle_raw_score)}}</div>
        <div><strong>total cycles</strong>: ${{point.num_cycles}}</div>
        <hr style="border:none;border-top:1px solid #e6dfd3;margin:8px 0;">
        ${{legs}}
      `;
    }}

    function renderDetail(point) {{
      const legs = point.leg_details.map((leg, index) => `
        <div class="detail-block">
          <div class="detail-key">Leg ${{index + 1}}</div>
          <div class="detail-value">${{leg.edge}}</div>
          <div>Instrument: <strong>${{leg.source_instrument}}</strong></div>
          <div>Direction: <strong>${{leg.direction}}</strong></div>
          <div>Tick time: <strong>${{leg.timestamp}}</strong></div>
          <div>Age at analysis time: <strong>${{Number(leg.age_seconds).toFixed(1)}}s</strong></div>
        </div>
      `).join("");

      document.getElementById("detailContent").innerHTML = `
        <div class="detail-block">
          <div class="detail-key">Analysis Time</div>
          <div class="detail-value">${{point.analysis_time}}</div>
        </div>
        <div class="detail-block">
          <div class="detail-key">Winning Cycle</div>
          <div class="detail-value">${{point.winning_cycle_path}}</div>
          <div>Friction: <strong>${{fmt(point.friction_score)}}</strong></div>
          <div>Raw cycle score: <strong>${{fmt(point.winning_cycle_raw_score)}}</strong></div>
          <div>Total cycles at this time: <strong>${{point.num_cycles}}</strong></div>
        </div>
        ${{legs}}
      `;
    }}

    syncAndRender();
  </script>
</body>
</html>
"""

    output_path.write_text(html, encoding="utf-8")


def write_cycle_explorer_report(
    *,
    dataset_name: str,
    cycle_labels: list[str],
    summary,
    points,
    output_path: Path,
) -> None:
    output_path.parent.mkdir(parents=True, exist_ok=True)

    payload = {
        "dataset_name": dataset_name,
        "cycle_labels": cycle_labels,
        "summary": None
        if summary is None
        else {
            "point_count": summary.point_count,
            "mean_friction_score": summary.mean_friction_score,
            "min_friction_score": summary.min_friction_score,
            "max_friction_score": summary.max_friction_score,
            "start": summary.start.isoformat(),
            "end": summary.end.isoformat(),
            "step_seconds": summary.step_seconds,
        },
        "points": [
            {
                "analysis_time": point.analysis_time.isoformat(),
                "scores": point.scores,
            }
            for point in points
        ],
    }

    html = f"""<!DOCTYPE html>
<html lang="en">
<head>
  <meta charset="utf-8">
  <title>FrictionGraph All Triangle Chains</title>
  <style>
    :root {{
      --bg: #f7f1e7;
      --panel: rgba(255,253,248,0.94);
      --ink: #23313a;
      --muted: #5c6870;
      --line: #d8cbb8;
      --grid: rgba(157,149,136,0.22);
      --c1: #0f8b8d;
      --c2: #c76b29;
      --c3: #6b5b95;
      --c4: #3e7c17;
    }}
    * {{ box-sizing: border-box; }}
    body {{
      margin: 0;
      background: linear-gradient(180deg, #fbf7ef 0%, #f7f1e7 100%);
      color: var(--ink);
      font-family: Georgia, "Times New Roman", serif;
    }}
    .wrap {{
      width: min(1440px, calc(100vw - 32px));
      margin: 20px auto 36px;
    }}
    h1 {{
      margin: 0;
      font-size: 54px;
      line-height: 1;
      letter-spacing: -0.03em;
    }}
    .sub {{
      margin: 8px 0 0;
      color: var(--muted);
      font-size: 16px;
      max-width: 980px;
    }}
    .grid {{
      display: grid;
      grid-template-columns: repeat(5, minmax(0, 1fr));
      gap: 14px;
      margin-top: 22px;
    }}
    .card, .panel {{
      background: var(--panel);
      border: 1px solid var(--line);
      border-radius: 24px;
      box-shadow: 0 10px 28px rgba(37,29,22,0.08);
    }}
    .card {{ padding: 16px 18px; }}
    .label {{
      color: var(--muted);
      font-size: 12px;
      letter-spacing: 0.08em;
      text-transform: uppercase;
    }}
    .value {{
      margin-top: 8px;
      font-size: 19px;
      font-weight: 700;
      line-height: 1.2;
      word-break: break-word;
    }}
    .panel {{
      margin-top: 18px;
      padding: 20px 22px;
    }}
    .panel-head {{
      display: flex;
      justify-content: space-between;
      gap: 16px;
      align-items: flex-start;
    }}
    .panel h2 {{
      margin: 0 0 14px;
      font-size: 28px;
      line-height: 1.05;
    }}
    .panel-meta {{
      color: var(--muted);
      font-size: 14px;
      line-height: 1.45;
      max-width: 600px;
    }}
    .legend {{
      display: flex;
      gap: 16px;
      flex-wrap: wrap;
      margin-top: 8px;
      color: var(--muted);
      font-size: 13px;
    }}
    .legend-item {{
      display: inline-flex;
      align-items: center;
      gap: 8px;
    }}
    .swatch {{
      width: 14px;
      height: 14px;
      border-radius: 999px;
      display: inline-block;
    }}
    svg {{ width: 100%; display: block; }}
    .axis {{ stroke: #9d9588; stroke-width: 1; }}
    .grid-line {{ stroke: var(--grid); stroke-width: 1; }}
    .window-overlay {{ fill: rgba(199,107,41,0.14); stroke: rgba(199,107,41,0.92); stroke-width: 2; }}
    .slider-grid {{
      display: grid;
      grid-template-columns: 1fr 1fr;
      gap: 16px;
      margin-top: 12px;
    }}
    .slider-label {{
      color: var(--muted);
      font-size: 12px;
      letter-spacing: 0.08em;
      text-transform: uppercase;
      margin-bottom: 6px;
    }}
    .slider-readout {{
      color: var(--ink);
      font-size: 13px;
      margin-top: 6px;
    }}
    input[type="range"] {{ width: 100%; }}
    .tooltip {{
      position: fixed;
      z-index: 1000;
      max-width: 320px;
      padding: 10px 12px;
      border: 1px solid var(--line);
      border-radius: 12px;
      background: rgba(255,253,248,0.98);
      color: var(--ink);
      box-shadow: 0 10px 24px rgba(37,29,22,0.16);
      font-size: 12px;
      line-height: 1.45;
      pointer-events: none;
      white-space: normal;
    }}
    .tooltip.hidden {{ display: none; }}
    .note {{
      margin-top: 10px;
      color: var(--muted);
      font-size: 14px;
      line-height: 1.45;
    }}
    .cursor-overlay {{
      fill: rgba(180, 83, 9, 0.10);
      stroke: rgba(180, 83, 9, 0.65);
      stroke-width: 1.2;
    }}
    .cursor-line {{
      stroke: #b45309;
      stroke-width: 1.6;
      stroke-dasharray: 4 4;
    }}
    .mode-toggle {{
      display: inline-flex;
      gap: 8px;
      padding: 6px;
      border: 1px solid var(--line);
      border-radius: 999px;
      background: rgba(255, 253, 248, 0.86);
      margin-bottom: 10px;
    }}
    .mode-toggle button {{
      border: 0;
      border-radius: 999px;
      padding: 8px 14px;
      background: transparent;
      color: var(--muted);
      font-size: 13px;
      font-weight: 600;
      cursor: pointer;
    }}
    .mode-toggle button.active {{
      background: #22313a;
      color: #fffdf8;
    }}
    .structural-mask {{
      fill: rgba(107, 114, 128, 0.22);
      stroke: rgba(75, 85, 99, 0.55);
      stroke-width: 1;
    }}
    .structural-mask-label {{
      fill: #5c6870;
      font-size: 12px;
    }}
    .table-wrap {{
      overflow-x: auto;
      border: 1px solid var(--line);
      border-radius: 16px;
      background: rgba(255, 253, 248, 0.88);
      margin-top: 12px;
    }}
    .small-table td, .small-table th {{
      font-size: 12px;
      padding: 8px 6px;
      white-space: nowrap;
    }}
    .matrix-table td, .matrix-table th {{
      font-size: 11px;
      padding: 6px 6px;
      white-space: nowrap;
      text-align: center;
    }}
    .matrix-table th:first-child,
    .matrix-table td:first-child {{
      text-align: left;
      position: sticky;
      left: 0;
      background: rgba(255, 253, 248, 0.96);
    }}
    @media (max-width: 1100px) {{
      .grid {{ grid-template-columns: repeat(2, minmax(0, 1fr)); }}
    }}
  </style>
</head>
<body>
  <div class="wrap">
    <h1>FrictionGraph All Triangle Chains</h1>
    <p class="sub">This view separates the current universe into its actual directed triangle chains, so one dominant chain no longer hides the behavior of the others.</p>

    <div class="grid">
      <div class="card"><div class="label">Dataset Range</div><div class="value" style="font-size:18px" id="datasetRange"></div></div>
      <div class="card"><div class="label">Replay Step</div><div class="value" id="stepSeconds"></div></div>
      <div class="card"><div class="label">Points</div><div class="value" id="pointCount"></div></div>
      <div class="card"><div class="label">Cycle Count</div><div class="value">{len(cycle_labels)}</div></div>
      <div class="card"><div class="label">Worst-Case Mean</div><div class="value" id="meanFriction"></div></div>
    </div>

    <div class="panel">
      <div class="panel-head">
        <h2>Overview</h2>
        <div class="panel-meta">Daily strongest friction per chain, using the normalized form <code>-abs(raw score)</code>. The selected day is highlighted below so you can see whether one chain is structurally dominating or whether multiple chains become noisy together.</div>
      </div>
      <div class="legend" id="legend"></div>
      <svg id="overviewTimeline" viewBox="0 0 1200 220" preserveAspectRatio="none"></svg>
      <div class="slider-grid">
        <div>
          <div class="slider-label">Day Start</div>
          <input id="dayStartSlider" type="range" min="0" max="0" value="0">
          <div class="slider-readout" id="dayStartReadout"></div>
        </div>
        <div>
          <div class="slider-label">Day End</div>
          <div class="slider-readout" id="dayEndReadout"></div>
        </div>
      </div>
    </div>

    <div class="panel">
      <div class="panel-head">
        <h2>Selected Day</h2>
        <div class="panel-meta">Minute-resolution lines for all directed triangles inside one day, plotted in the normalized friction form <code>-abs(raw score)</code>. Hover any point to see which chain it belongs to and what score it had at that exact time.</div>
      </div>
      <div class="mode-toggle" id="viewModeToggle">
        <button id="rawModeButton" class="active" type="button">Raw</button>
        <button id="residualModeButton" type="button">Residual View</button>
      </div>
      <svg id="dayTimeline" viewBox="0 0 1200 480" preserveAspectRatio="none"></svg>
      <div class="slider-grid">
        <div>
          <div class="slider-label">Cursor Start</div>
          <input id="cursorStartSlider" type="range" min="0" max="0" value="0">
          <div class="slider-readout" id="cursorStartReadout"></div>
        </div>
        <div>
          <div class="slider-label">Cursor End</div>
          <input id="cursorEndSlider" type="range" min="0" max="0" value="0">
          <div class="slider-readout" id="cursorEndReadout"></div>
        </div>
      </div>
      <div class="note">This page is intentionally chain-separated so you can see whether instability belongs to one structural weak link or appears across multiple triangles within a single trading day.</div>
    </div>

    <div class="panel">
      <div class="panel-head">
        <h2>Selected Interval Table</h2>
        <div class="panel-meta">These tables are computed from the original minute-level analysis points inside the cursor interval, not from the compressed render buckets. Structural width is currently defined as <code>mean(chain RMSD) + mean pairwise gap</code>.</div>
      </div>
      <div class="table-wrap">
        <table class="small-table">
          <thead>
            <tr><th>Metric</th><th>Value</th><th>Definition</th></tr>
          </thead>
          <tbody id="daySummaryTable"></tbody>
        </table>
      </div>
      <div class="table-wrap">
        <table class="small-table">
          <thead>
            <tr>
              <th>Chain</th>
              <th>Samples</th>
              <th>Mean</th>
              <th>Min</th>
              <th>Max</th>
              <th>RMSD</th>
            </tr>
          </thead>
          <tbody id="chainStatsTable"></tbody>
        </table>
      </div>
      <div class="table-wrap">
        <table class="matrix-table">
          <thead id="correlationHead"></thead>
          <tbody id="correlationBody"></tbody>
        </table>
      </div>
    </div>
  </div>
  <div id="tooltip" class="tooltip hidden"></div>

  <script id="cycle-data" type="application/json">{json.dumps(payload)}</script>
  <script>
    const payload = JSON.parse(document.getElementById("cycle-data").textContent);
    const summary = payload.summary;
    const cycleLabels = payload.cycle_labels;
    const points = payload.points;
    const tooltip = document.getElementById("tooltip");
    const colors = ["var(--c1)", "var(--c2)", "var(--c3)", "var(--c4)"];

    function fmt(value, digits = 6) {{
      return Number(value).toFixed(digits);
    }}
    function fmtScaled(value, digits = 2) {{
      return (Number(value) * 1e5).toFixed(digits);
    }}
    function frictionValue(rawScore) {{
      return -Math.abs(Number(rawScore));
    }}

    document.getElementById("datasetRange").textContent = `${{summary.start}} -> ${{summary.end}}`;
    document.getElementById("stepSeconds").textContent = `${{summary.step_seconds}}s`;
    document.getElementById("pointCount").textContent = summary.point_count;
    document.getElementById("meanFriction").textContent = fmt(summary.mean_friction_score);

    document.getElementById("legend").innerHTML = cycleLabels.map((label, index) => `
      <span class="legend-item"><span class="swatch" style="background:${{colors[index % colors.length]}}"></span>${{label}}</span>
    `).join("");

    const sortedPoints = [...points].sort(
      (a, b) => new Date(a.analysis_time).getTime() - new Date(b.analysis_time).getTime()
    );
    const dailyOverview = buildDailyOverview(sortedPoints);
    const dayKeys = dailyOverview.map((point) => point.analysis_time.slice(0, 10));
    const dayStartSlider = document.getElementById("dayStartSlider");
    const cursorStartSlider = document.getElementById("cursorStartSlider");
    const cursorEndSlider = document.getElementById("cursorEndSlider");
    const rawModeButton = document.getElementById("rawModeButton");
    const residualModeButton = document.getElementById("residualModeButton");
    dayStartSlider.max = Math.max(dayKeys.length - 1, 0);
    dayStartSlider.value = 0;
    dayStartSlider.addEventListener("input", syncAndRender);
    let currentDayVisible = [];
    let currentViewMode = "raw";

    rawModeButton.addEventListener("click", () => {{
      currentViewMode = "raw";
      rawModeButton.classList.add("active");
      residualModeButton.classList.remove("active");
      syncCursorAndRender();
    }});
    residualModeButton.addEventListener("click", () => {{
      currentViewMode = "residual";
      residualModeButton.classList.add("active");
      rawModeButton.classList.remove("active");
      syncCursorAndRender();
    }});

    function buildDailyOverview(inputPoints) {{
      const byDay = new Map();
      inputPoints.forEach((point) => {{
        const key = new Date(point.analysis_time).toISOString().slice(0, 10);
        if (!byDay.has(key)) {{
          byDay.set(key, {{
            analysis_time: `${{key}}T00:00:00+00:00`,
            scores: Object.fromEntries(cycleLabels.map((label) => [label, null])),
          }});
        }}
        const bucket = byDay.get(key);
        cycleLabels.forEach((label) => {{
          const rawValue = point.scores[label];
          if (rawValue == null) return;
          const value = frictionValue(rawValue);
          if (bucket.scores[label] == null || value < bucket.scores[label]) {{
            bucket.scores[label] = value;
          }}
        }});
      }});
      return Array.from(byDay.values()).sort(
        (a, b) => new Date(a.analysis_time).getTime() - new Date(b.analysis_time).getTime()
      );
    }}

    function syncAndRender() {{
      const dayIndex = Number(dayStartSlider.value);
      const dayStart = new Date(`${{dayKeys[dayIndex]}}T00:00:00+00:00`);
      const dayEnd = new Date(dayStart.getTime() + 24 * 3600 * 1000);
      document.getElementById("dayStartReadout").textContent = dayStart.toISOString();
      document.getElementById("dayEndReadout").textContent = dayEnd.toISOString();
      drawOverview(dayIndex);
      currentDayVisible = sortedPoints.filter((point) => {{
        const ts = new Date(point.analysis_time).getTime();
        return ts >= dayStart.getTime() && ts < dayEnd.getTime();
      }});
      const lastIndex = Math.max(currentDayVisible.length - 1, 0);
      cursorStartSlider.max = lastIndex;
      cursorEndSlider.max = lastIndex;
      cursorStartSlider.value = 0;
      cursorEndSlider.value = lastIndex;
      cursorStartSlider.oninput = () => syncCursorAndRender();
      cursorEndSlider.oninput = () => syncCursorAndRender();
      syncCursorAndRender();
    }}

    function syncCursorAndRender() {{
      if (!currentDayVisible.length) {{
        document.getElementById("cursorStartReadout").textContent = "n/a";
        document.getElementById("cursorEndReadout").textContent = "n/a";
        renderIntervalTables([]);
        drawDayTimeline([], 0, 0);
        return;
      }}

      let startIndex = Number(cursorStartSlider.value);
      let endIndex = Number(cursorEndSlider.value);

      if (startIndex >= endIndex) {{
        if (document.activeElement === cursorStartSlider) {{
          startIndex = Math.max(0, endIndex - 1);
          cursorStartSlider.value = startIndex;
        }} else {{
          endIndex = Math.min(currentDayVisible.length - 1, startIndex + 1);
          cursorEndSlider.value = endIndex;
        }}
      }}

      const interval = currentDayVisible.slice(startIndex, endIndex + 1);
      document.getElementById("cursorStartReadout").textContent = interval[0].analysis_time;
      document.getElementById("cursorEndReadout").textContent = interval[interval.length - 1].analysis_time;
      renderIntervalTables(interval);
      drawDayTimeline(currentDayVisible, startIndex, endIndex);
    }}

    function collectRange(values) {{
      const present = values.filter((value) => value != null);
      return {{
        min: Math.min(...present),
        max: Math.max(...present),
      }};
    }}

    function drawOverview(dayIndex) {{
      const svg = document.getElementById("overviewTimeline");
      const width = 1200;
      const height = 220;
      const pad = {{ left: 72, right: 24, top: 24, bottom: 30 }};
      const innerW = width - pad.left - pad.right;
      const innerH = height - pad.top - pad.bottom;
      const allValues = dailyOverview.flatMap((point) => cycleLabels.map((label) => point.scores[label]).filter((v) => v != null));
      const yRange = collectRange(allValues);
      const ySpan = yRange.max - yRange.min || 1;
      const firstTime = new Date(dailyOverview[0].analysis_time).getTime();
      const lastTime = new Date(dailyOverview[dailyOverview.length - 1].analysis_time).getTime();
      const xSpan = Math.max(lastTime - firstTime, 1);

      let markup = `
        <line class="axis" x1="${{pad.left}}" y1="${{height - pad.bottom}}" x2="${{width - pad.right}}" y2="${{height - pad.bottom}}"></line>
        <line class="axis" x1="${{pad.left}}" y1="${{pad.top}}" x2="${{pad.left}}" y2="${{height - pad.bottom}}"></line>
      `;

      cycleLabels.forEach((label, labelIndex) => {{
        const pathParts = [];
        dailyOverview.forEach((point, index) => {{
          const value = point.scores[label];
          if (value == null) return;
          const x = pad.left + ((new Date(point.analysis_time).getTime() - firstTime) / xSpan) * innerW;
          const y = pad.top + ((yRange.max - value) / ySpan) * innerH;
          pathParts.push(`${{pathParts.length === 0 ? "M" : "L"}}${{x}},${{y}}`);
        }});
        markup += `<path d="${{pathParts.join(" ")}}" fill="none" stroke="${{colors[labelIndex % colors.length]}}" stroke-width="1.6"></path>`;
      }});

      const selected = dailyOverview[dayIndex];
      const nextSelected = dailyOverview[Math.min(dayIndex + 1, dailyOverview.length - 1)];
      const startTime = new Date(selected.analysis_time).getTime();
      const endTime = dayIndex < dailyOverview.length - 1
        ? new Date(nextSelected.analysis_time).getTime()
        : startTime + 24 * 3600 * 1000;
      const x1 = pad.left + ((startTime - firstTime) / xSpan) * innerW;
      const x2 = pad.left + ((endTime - firstTime) / xSpan) * innerW;
      markup += `<rect class="window-overlay" x="${{x1}}" y="${{pad.top}}" width="${{Math.max(x2 - x1, 2)}}" height="${{innerH}}"></rect>`;
      svg.innerHTML = markup;
    }}

    function buildDayBuckets(visiblePoints) {{
      const maxBuckets = 720;
      const bucketSize = Math.max(1, Math.ceil(visiblePoints.length / maxBuckets));
      const buckets = [];

      for (let start = 0; start < visiblePoints.length; start += bucketSize) {{
        const slice = visiblePoints.slice(start, start + bucketSize);
        if (slice.length === 0) continue;
        const representative = {{
          analysis_time: slice[0].analysis_time,
          scores: {{}},
        }};

        cycleLabels.forEach((label) => {{
          let bestRaw = null;
          let bestFriction = null;
          slice.forEach((point) => {{
            const rawValue = point.scores[label];
            if (rawValue == null) return;
            const friction = frictionValue(rawValue);
            if (bestFriction == null || friction < bestFriction) {{
              bestFriction = friction;
              bestRaw = rawValue;
            }}
          }});
          representative.scores[label] = bestRaw;
        }});

        buckets.push(representative);
      }}

      return buckets;
    }}

    function drawDayTimeline(dayVisible, cursorStartIndex, cursorEndIndex) {{
      const svg = document.getElementById("dayTimeline");
      const width = 1200;
      const height = 480;
      const pad = {{ left: 72, right: 24, top: 24, bottom: 42 }};
      const innerW = width - pad.left - pad.right;
      const innerH = height - pad.top - pad.bottom;
      const visible = dayVisible;
      if (visible.length === 0) {{
        svg.innerHTML = `
          <text x="72" y="80" font-size="16" fill="#5c6870">No points available for this day.</text>
        `;
        return;
      }}
      const bucketed = buildDayBuckets(visible);
      const allValues = bucketed.flatMap((point) => cycleLabels.map((label) => frictionValue(point.scores[label])).filter((v) => !Number.isNaN(v)));
      const yRange = collectRange(allValues);
      const ySpan = yRange.max - yRange.min || 1;
      const firstTime = new Date(bucketed[0].analysis_time).getTime();
      const lastTime = new Date(bucketed[bucketed.length - 1].analysis_time).getTime();
      const xSpan = Math.max(lastTime - firstTime, 1);
      const xTickCount = 7;
      const yTickCount = 5;
      const dayStartUtc = new Date(visible[0].analysis_time);
      dayStartUtc.setUTCHours(0, 0, 0, 0);
      const weekday = dayStartUtc.getUTCDay();
      const isWeekendDay = weekday === 0 || weekday === 6;
      const structuralStartUtc = new Date(dayStartUtc.getTime());
      structuralStartUtc.setUTCHours(20, 0, 0, 0);
      const structuralX = isWeekendDay
        ? pad.left
        : pad.left + ((structuralStartUtc.getTime() - firstTime) / xSpan) * innerW;
      const structuralXClamped = Math.max(pad.left, Math.min(width - pad.right, structuralX));

      let markup = `
        <line class="axis" x1="${{pad.left}}" y1="${{height - pad.bottom}}" x2="${{width - pad.right}}" y2="${{height - pad.bottom}}"></line>
        <line class="axis" x1="${{pad.left}}" y1="${{pad.top}}" x2="${{pad.left}}" y2="${{height - pad.bottom}}"></line>
      `;

      for (let i = 0; i < yTickCount; i += 1) {{
        const ratio = i / (yTickCount - 1);
        const value = yRange.max - ratio * ySpan;
        const y = pad.top + ratio * innerH;
        markup += `
          <line class="grid-line" x1="${{pad.left}}" y1="${{y}}" x2="${{width - pad.right}}" y2="${{y}}"></line>
          <line class="axis" x1="${{pad.left - 6}}" y1="${{y}}" x2="${{pad.left}}" y2="${{y}}"></line>
          <text x="${{pad.left - 64}}" y="${{y + 4}}" font-size="11" fill="#5c6870">${{fmtScaled(value)}}</text>
        `;
      }}

      for (let i = 0; i < xTickCount; i += 1) {{
        const ratio = i / (xTickCount - 1);
        const x = pad.left + ratio * innerW;
        const timestamp = new Date(firstTime + ratio * xSpan);
        const label = timestamp.toISOString().slice(5, 16).replace("T", " ");
        markup += `
          <line class="axis" x1="${{x}}" y1="${{height - pad.bottom}}" x2="${{x}}" y2="${{height - pad.bottom + 6}}"></line>
          <text x="${{x - 24}}" y="${{height - pad.bottom + 20}}" font-size="11" fill="#5c6870">${{label}}</text>
        `;
      }}

      const startPoint = visible[Math.max(0, Math.min(cursorStartIndex, visible.length - 1))];
      const endPoint = visible[Math.max(0, Math.min(cursorEndIndex, visible.length - 1))];
      const startTime = new Date(startPoint.analysis_time).getTime();
      const endTime = new Date(endPoint.analysis_time).getTime();
      const x1 = pad.left + ((startTime - firstTime) / xSpan) * innerW;
      const x2 = pad.left + ((endTime - firstTime) / xSpan) * innerW;
      if (currentViewMode === "residual") {{
        markup += `
          <rect class="structural-mask" x="${{structuralXClamped}}" y="${{pad.top}}" width="${{Math.max((width - pad.right) - structuralXClamped, 0)}}" height="${{innerH}}"></rect>
          <text class="structural-mask-label" x="${{Math.min(structuralXClamped + 10, width - pad.right - 180)}}" y="${{pad.top + 18}}">${{isWeekendDay ? "weekend structural zone" : "20:00+ structural zone"}}</text>
        `;
      }}
      markup += `
        <rect class="cursor-overlay" x="${{x1}}" y="${{pad.top}}" width="${{Math.max(x2 - x1, 2)}}" height="${{innerH}}"></rect>
        <line class="cursor-line" x1="${{x1}}" y1="${{pad.top}}" x2="${{x1}}" y2="${{height - pad.bottom}}"></line>
        <line class="cursor-line" x1="${{x2}}" y1="${{pad.top}}" x2="${{x2}}" y2="${{height - pad.bottom}}"></line>
      `;

      const maxCircleCountPerCycle = 180;
      const pointStride = Math.max(1, Math.ceil(bucketed.length / maxCircleCountPerCycle));

      cycleLabels.forEach((label, labelIndex) => {{
        const pathParts = [];
        let pointMarkup = "";
        bucketed.forEach((point, pointIndex) => {{
          const rawValue = point.scores[label];
          if (rawValue == null) return;
          const value = frictionValue(rawValue);
          const timeValue = new Date(point.analysis_time).getTime();
          const x = pad.left + ((timeValue - firstTime) / xSpan) * innerW;
          const y = pad.top + ((yRange.max - value) / ySpan) * innerH;
          pathParts.push(`${{pathParts.length === 0 ? "M" : "L"}}${{x}},${{y}}`);
          if (pointIndex % pointStride === 0) {{
            pointMarkup += `<circle class="timeline-point" data-time="${{point.analysis_time}}" data-cycle="${{label}}" cx="${{x}}" cy="${{y}}" r="1.8" fill="${{colors[labelIndex % colors.length]}}"></circle>`;
          }}
        }});
        markup += `<path d="${{pathParts.join(" ")}}" fill="none" stroke="${{colors[labelIndex % colors.length]}}" stroke-width="1.6"></path>`;
        markup += pointMarkup;
      }});

      svg.innerHTML = markup;

      svg.querySelectorAll(".timeline-point").forEach((node) => {{
        node.addEventListener("mouseenter", (event) => {{
          const time = node.dataset.time;
          const cycle = node.dataset.cycle;
          const point = bucketed.find((item) => item.analysis_time === time);
          if (!point) return;
          tooltip.innerHTML = `
            <div><strong>analysis time</strong>: ${{point.analysis_time}}</div>
            <div><strong>cycle</strong>: ${{cycle}}</div>
            <div><strong>raw cycle score</strong>: ${{fmt(point.scores[cycle])}}</div>
            <div><strong>friction form</strong>: ${{fmt(frictionValue(point.scores[cycle]))}}</div>
          `;
          tooltip.classList.remove("hidden");
          tooltip.style.left = `${{event.clientX + 14}}px`;
          tooltip.style.top = `${{event.clientY + 14}}px`;
        }});
        node.addEventListener("mousemove", (event) => {{
          tooltip.style.left = `${{event.clientX + 14}}px`;
          tooltip.style.top = `${{event.clientY + 14}}px`;
        }});
        node.addEventListener("mouseleave", () => {{
          tooltip.classList.add("hidden");
        }});
      }});
    }}

    function computeSeriesStats(values) {{
      if (!values.length) {{
        return {{ samples: 0, mean: null, min: null, max: null, rmsd: null }};
      }}
      const mean = values.reduce((sum, value) => sum + value, 0) / values.length;
      const min = Math.min(...values);
      const max = Math.max(...values);
      const rmsd = Math.sqrt(values.reduce((sum, value) => sum + Math.pow(value - mean, 2), 0) / values.length);
      return {{ samples: values.length, mean, min, max, rmsd }};
    }}

    function computeCorrelation(valuesA, valuesB) {{
      const paired = [];
      for (let i = 0; i < Math.min(valuesA.length, valuesB.length); i += 1) {{
        if (valuesA[i] == null || valuesB[i] == null) continue;
        paired.push([valuesA[i], valuesB[i]]);
      }}
      if (paired.length < 2) return null;
      const meanA = paired.reduce((sum, pair) => sum + pair[0], 0) / paired.length;
      const meanB = paired.reduce((sum, pair) => sum + pair[1], 0) / paired.length;
      let cov = 0;
      let varA = 0;
      let varB = 0;
      paired.forEach(([a, b]) => {{
        cov += (a - meanA) * (b - meanB);
        varA += Math.pow(a - meanA, 2);
        varB += Math.pow(b - meanB, 2);
      }});
      if (varA === 0 || varB === 0) return null;
      return cov / Math.sqrt(varA * varB);
    }}

    function computeMeanPairGap(seriesMap) {{
      let gapSum = 0;
      let gapCount = 0;
      for (let i = 0; i < cycleLabels.length; i += 1) {{
        for (let j = i + 1; j < cycleLabels.length; j += 1) {{
          const left = seriesMap[cycleLabels[i]];
          const right = seriesMap[cycleLabels[j]];
          let localSum = 0;
          let localCount = 0;
          for (let k = 0; k < Math.min(left.length, right.length); k += 1) {{
            if (left[k] == null || right[k] == null) continue;
            localSum += Math.abs(left[k] - right[k]);
            localCount += 1;
          }}
          if (localCount > 0) {{
            gapSum += localSum / localCount;
            gapCount += 1;
          }}
        }}
      }}
      return gapCount > 0 ? gapSum / gapCount : null;
    }}

    function renderIntervalTables(visible) {{
      if (!visible.length) {{
        document.getElementById("daySummaryTable").innerHTML = `<tr><td colspan="3">No interval selected.</td></tr>`;
        document.getElementById("chainStatsTable").innerHTML = "";
        document.getElementById("correlationHead").innerHTML = "";
        document.getElementById("correlationBody").innerHTML = "";
        return;
      }}

      const seriesMap = Object.fromEntries(
        cycleLabels.map((label) => [label, visible.map((point) => {{
          const rawValue = point.scores[label];
          return rawValue == null ? null : frictionValue(rawValue);
        }})])
      );

      const chainStats = cycleLabels.map((label) => {{
        const values = seriesMap[label].filter((value) => value != null);
        return {{
          label,
          ...computeSeriesStats(values),
        }};
      }});

      const rmsdValues = chainStats.map((item) => item.rmsd).filter((value) => value != null);
      const meanRmsd = rmsdValues.length
        ? rmsdValues.reduce((sum, value) => sum + value, 0) / rmsdValues.length
        : null;

      const crossSectionWidths = visible.map((point) => {{
        const values = cycleLabels
          .map((label) => point.scores[label])
          .filter((value) => value != null)
          .map((value) => frictionValue(value));
        if (values.length < 2) return null;
        return Math.max(...values) - Math.min(...values);
      }}).filter((value) => value != null);

      const meanCrossWidth = crossSectionWidths.length
        ? crossSectionWidths.reduce((sum, value) => sum + value, 0) / crossSectionWidths.length
        : null;
      const maxCrossWidth = crossSectionWidths.length ? Math.max(...crossSectionWidths) : null;
      const meanPairGap = computeMeanPairGap(seriesMap);
      const structuralWidth = (meanRmsd != null && meanPairGap != null) ? meanRmsd + meanPairGap : null;

      const summaryRows = [
        ["Interval Start", visible[0].analysis_time, "UTC start of the cursor interval"],
        ["Interval End", visible[visible.length - 1].analysis_time, "UTC end of the cursor interval"],
        ["Minute Points", String(visible.length), "Original minute-level analysis points inside the cursor interval"],
        ["Cycle Count", String(cycleLabels.length), "Directed triangle chains currently active in the universe"],
        ["Mean Chain RMSD", meanRmsd == null ? "n/a" : fmt(meanRmsd), "Average per-chain RMSD around each chain's own daily mean"],
        ["Mean Pair Gap", meanPairGap == null ? "n/a" : fmt(meanPairGap), "Average pairwise absolute daily gap across chains"],
        ["Structure Width", structuralWidth == null ? "n/a" : fmt(structuralWidth), "Defined here as mean(chain RMSD) + mean(pair gap)"],
        ["Mean Cross Width", meanCrossWidth == null ? "n/a" : fmt(meanCrossWidth), "Average cross-sectional width max(chain)-min(chain) across timestamps"],
        ["Max Cross Width", maxCrossWidth == null ? "n/a" : fmt(maxCrossWidth), "Maximum cross-sectional width observed inside this day"],
      ];

      document.getElementById("daySummaryTable").innerHTML = summaryRows.map((row) => `
        <tr>
          <td>${{row[0]}}</td>
          <td>${{row[1]}}</td>
          <td>${{row[2]}}</td>
        </tr>
      `).join("");

      document.getElementById("chainStatsTable").innerHTML = chainStats.map((item) => `
        <tr>
          <td>${{item.label}}</td>
          <td>${{item.samples}}</td>
          <td>${{item.mean == null ? "n/a" : fmt(item.mean)}}</td>
          <td>${{item.min == null ? "n/a" : fmt(item.min)}}</td>
          <td>${{item.max == null ? "n/a" : fmt(item.max)}}</td>
          <td>${{item.rmsd == null ? "n/a" : fmt(item.rmsd)}}</td>
        </tr>
      `).join("");

      document.getElementById("correlationHead").innerHTML = `
        <tr>
          <th>Chain</th>
          ${{cycleLabels.map((label) => `<th>${{label}}</th>`).join("")}}
        </tr>
      `;
      document.getElementById("correlationBody").innerHTML = cycleLabels.map((rowLabel) => `
        <tr>
          <td>${{rowLabel}}</td>
          ${{cycleLabels.map((colLabel) => {{
            const corr = computeCorrelation(seriesMap[rowLabel], seriesMap[colLabel]);
            return `<td>${{corr == null ? "n/a" : corr.toFixed(2)}}</td>`;
          }}).join("")}}
        </tr>
      `).join("");
    }}

    syncAndRender();
  </script>
</body>
</html>
"""

    output_path.write_text(html, encoding="utf-8")
