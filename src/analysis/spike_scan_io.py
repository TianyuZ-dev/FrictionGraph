import json
from datetime import datetime
from pathlib import Path

from src.analysis.event_replay import EventReplayPoint
from src.analysis.spike_scan import SpikeScanSummary


def write_spike_scan_results(
    points: list[EventReplayPoint],
    summary: SpikeScanSummary,
    dataset_name: str,
    output_path: Path,
) -> None:
    output_path.parent.mkdir(parents=True, exist_ok=True)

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

    output_path.write_text(
        json.dumps(payload, ensure_ascii=True, indent=2),
        encoding="utf-8",
    )


def read_spike_scan_results(
    input_path: Path,
) -> tuple[str, SpikeScanSummary, list[EventReplayPoint]]:
    payload = json.loads(input_path.read_text(encoding="utf-8"))
    dataset_name = str(payload["dataset_name"])
    summary_payload = payload["summary"]

    summary = SpikeScanSummary(
        point_count=int(summary_payload["point_count"]),
        mean_friction_score=float(summary_payload["mean_friction_score"]),
        min_friction_score=float(summary_payload["min_friction_score"]),
        max_friction_score=float(summary_payload["max_friction_score"]),
        start=datetime.fromisoformat(str(summary_payload["start"])),
        end=datetime.fromisoformat(str(summary_payload["end"])),
        step_seconds=int(summary_payload["step_seconds"]),
    )

    points = [
        EventReplayPoint(
            analysis_time=datetime.fromisoformat(str(point["analysis_time"])),
            friction_score=float(point["friction_score"]),
            raw_min_score=float(point["raw_min_score"]),
            raw_max_score=float(point["raw_max_score"]),
            num_cycles=int(point["num_cycles"]),
            winning_cycle_path=str(point["winning_cycle_path"]),
            winning_cycle_raw_score=float(point["winning_cycle_raw_score"]),
            leg_details=list(point["leg_details"]),
        )
        for point in payload["points"]
    ]

    return dataset_name, summary, points
