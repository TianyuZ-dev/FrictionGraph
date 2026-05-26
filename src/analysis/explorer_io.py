import json
from datetime import datetime
from pathlib import Path

from src.analysis.event_replay import EventReplayPoint
from src.analysis.spike_scan import ExplorerScanResult, SpikeScanSummary, TimelinePoint


def write_explorer_results(
    result: ExplorerScanResult,
    dataset_name: str,
    output_path: Path,
) -> None:
    output_path.parent.mkdir(parents=True, exist_ok=True)

    summary = result.summary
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
            for point in result.timeline_points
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
            for point in result.top_points
        ],
    }

    output_path.write_text(
        json.dumps(payload, ensure_ascii=True, indent=2),
        encoding="utf-8",
    )


def read_explorer_results(
    input_path: Path,
) -> tuple[str, ExplorerScanResult]:
    payload = json.loads(input_path.read_text(encoding="utf-8"))
    dataset_name = str(payload["dataset_name"])
    summary_payload = payload["summary"]

    summary = None
    if summary_payload is not None:
        summary = SpikeScanSummary(
            point_count=int(summary_payload["point_count"]),
            mean_friction_score=float(summary_payload["mean_friction_score"]),
            min_friction_score=float(summary_payload["min_friction_score"]),
            max_friction_score=float(summary_payload["max_friction_score"]),
            start=datetime.fromisoformat(str(summary_payload["start"])),
            end=datetime.fromisoformat(str(summary_payload["end"])),
            step_seconds=int(summary_payload["step_seconds"]),
        )

    timeline_points = [
        TimelinePoint(
            analysis_time=datetime.fromisoformat(str(point["analysis_time"])),
            friction_score=float(point["friction_score"]),
            winning_cycle_path=(
                None
                if point.get("winning_cycle_path") is None
                else str(point["winning_cycle_path"])
            ),
            winning_cycle_raw_score=(
                None
                if point.get("winning_cycle_raw_score") is None
                else float(point["winning_cycle_raw_score"])
            ),
            num_cycles=(
                None
                if point.get("num_cycles") is None
                else int(point["num_cycles"])
            ),
        )
        for point in payload["timeline_points"]
    ]

    top_points = [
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
        for point in payload["top_points"]
    ]

    return dataset_name, ExplorerScanResult(
        timeline_points=timeline_points,
        top_points=top_points,
        summary=summary,
    )
