from datetime import UTC, datetime
from pathlib import Path

from src.config.historical_config import HistoricalWindowConfig


INGEST_LOG_PATH = Path("logs/historical_ingest_log.txt")


def load_completed_window_signatures(
    log_path: Path = INGEST_LOG_PATH,
) -> set[str]:
    if not log_path.exists():
        return set()

    signatures: set[str] = set()

    for line in log_path.read_text(encoding="utf-8").splitlines():
        stripped = line.strip()

        if not stripped or stripped.startswith("#"):
            continue

        signatures.add(stripped)

    return signatures


def append_completed_window(
    window: HistoricalWindowConfig,
    log_path: Path = INGEST_LOG_PATH,
) -> None:
    completed_at = datetime.now(UTC).isoformat()
    signature = build_window_signature(window)
    line = f"{signature}|completed_at={completed_at}\n"

    with log_path.open("a", encoding="utf-8") as handle:
        handle.write(line)


def build_window_signature(window: HistoricalWindowConfig) -> str:
    instrument_names = ",".join(instrument.name for instrument in window.instruments)

    return (
        f"name={window.name}"
        f"|category={window.category}"
        f"|start={window.start.isoformat()}"
        f"|end={window.end.isoformat()}"
        f"|instruments={instrument_names}"
    )


def is_window_already_completed(
    window: HistoricalWindowConfig,
    completed_signatures: set[str],
) -> bool:
    signature_prefix = build_window_signature(window)

    return any(
        line.startswith(signature_prefix)
        for line in completed_signatures
    )
