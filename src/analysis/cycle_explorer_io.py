import json
from datetime import datetime
from pathlib import Path

from src.analysis.cycle_explorer import CycleExplorerResult, CycleTimelinePoint
from src.analysis.spike_scan import SpikeScanSummary


def write_cycle_explorer_results(
    result: CycleExplorerResult,
    dataset_name: str,
    output_path: Path,
) -> None:
    output_path.parent.mkdir(parents=True, exist_ok=True)

    summary = result.summary
    payload = {
        "dataset_name": dataset_name,
        "cycle_labels": result.cycle_labels,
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
            for point in result.points
        ],
    }

    temporary_path = output_path.with_suffix(f"{output_path.suffix}.tmp")
    temporary_path.write_text(
        json.dumps(payload, ensure_ascii=True, indent=2),
        encoding="utf-8",
    )
    temporary_path.replace(output_path)


def read_cycle_explorer_results(
    input_path: Path,
) -> tuple[str, CycleExplorerResult]:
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

    points = [
        CycleTimelinePoint(
            analysis_time=datetime.fromisoformat(str(point["analysis_time"])),
            scores={str(key): float(value) for key, value in point["scores"].items()},
        )
        for point in payload["points"]
    ]

    return dataset_name, CycleExplorerResult(
        cycle_labels=[str(label) for label in payload["cycle_labels"]],
        points=points,
        summary=summary,
    )
