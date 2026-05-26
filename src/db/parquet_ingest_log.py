from datetime import datetime
from pathlib import Path


PARQUET_INGEST_LOG_PATH = Path("logs/parquet_ingest_log.txt")


def load_completed_chunk_signatures(
    log_path: Path = PARQUET_INGEST_LOG_PATH,
) -> set[str]:
    if not log_path.exists():
        return set()

    return {
        _extract_signature(line.strip())
        for line in log_path.read_text(encoding="utf-8").splitlines()
        if line.strip()
    }


def build_chunk_signature(
    dataset_name: str,
    instrument_name: str,
    chunk_start: str,
    chunk_end: str,
) -> str:
    return (
        f"dataset={dataset_name}"
        f"|instrument={instrument_name}"
        f"|start={chunk_start}"
        f"|end={chunk_end}"
    )


def append_completed_chunk_signature(
    signature: str,
    log_path: Path = PARQUET_INGEST_LOG_PATH,
) -> None:
    log_path.parent.mkdir(parents=True, exist_ok=True)
    timestamp = datetime.now().astimezone().isoformat()
    with log_path.open("a", encoding="utf-8") as handle:
        handle.write(f"{signature}|completed_at={timestamp}\n")


def _extract_signature(line: str) -> str:
    if "|completed_at=" in line:
        return line.split("|completed_at=", 1)[0]

    return line
