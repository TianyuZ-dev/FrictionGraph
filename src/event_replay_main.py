from pathlib import Path
import sys

from src.analysis.event_replay import (
    compute_event_replay_points,
    summarize_event_replay_points,
)
from src.analysis.reporting import write_event_replay_report
from src.config.historical_config import (
    get_event_replay_config_by_name,
    get_historical_window_by_name,
)
from src.db.database import get_connection, initialize_database


def main() -> None:
    initialize_database()
    connection = get_connection()

    replay_name = "us_china_tariff_shock_apr02"

    if len(sys.argv) > 1:
        replay_name = sys.argv[1]

    replay_config = get_event_replay_config_by_name(replay_name)
    event_window = get_historical_window_by_name(replay_config.event_window_name)
    instruments = [instrument.name for instrument in event_window.instruments]

    points = compute_event_replay_points(
        connection=connection,
        instruments=instruments,
        anchor=replay_config.anchor,
        pre_hours=replay_config.pre_hours,
        post_hours=replay_config.post_hours,
        step_seconds=replay_config.step_seconds,
    )
    summary = summarize_event_replay_points(points)

    print(f"Replay points computed: {len(points)}")

    if summary is None:
        print("No replay points could be computed.")
        connection.close()
        return

    print(f"Mean friction score: {summary.mean_friction_score:.6f}")
    print(f"Min friction score: {summary.min_friction_score:.6f}")
    print(f"Max friction score: {summary.max_friction_score:.6f}")

    report_path = Path(f"reports/{replay_name}.html")
    write_event_replay_report(
        points=points,
        summary=summary,
        event_name=replay_name,
        anchor=replay_config.anchor,
        output_path=report_path,
    )
    print(f"Replay HTML report written to: {report_path}")

    connection.close()


if __name__ == "__main__":
    main()
