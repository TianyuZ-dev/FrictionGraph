from datetime import timedelta
from time import monotonic, sleep

from src.config.parquet_jobs import load_parquet_dataset_jobs
from src.data.dukascopy_loader import load_dukascopy_fx_ticks_for_window
from src.db.parquet_ingest_log import (
    append_completed_chunk_signature,
    build_chunk_signature,
    load_completed_chunk_signatures,
)
from src.storage.parquet_store import write_tick_batch_to_parquet


INSTRUMENT_PAUSE_SECONDS = 1.0
CHUNK_PAUSE_SECONDS = 3.0


def main() -> None:
    jobs = load_parquet_dataset_jobs()
    completed_signatures = load_completed_chunk_signatures()
    total_signatures = _build_all_expected_signatures(jobs)
    started_at = monotonic()

    _render_progress(
        completed_count=_count_completed_signatures(
            completed_signatures,
            total_signatures,
        ),
        total_count=len(total_signatures),
        started_at=started_at,
    )

    for job in jobs:
        print(f"Dataset job: {job.name}")
        print(f"Date range: {job.start.isoformat()} -> {job.end.isoformat()}")
        print(f"Chunk days: {job.chunk_days}")
        print(f"Output root: {job.output_root}")
        _render_progress(
            completed_count=_count_completed_signatures(
                completed_signatures,
                total_signatures,
            ),
            total_count=len(total_signatures),
            started_at=started_at,
        )

        chunk_start = job.start
        chunk_delta = timedelta(days=job.chunk_days)

        while chunk_start < job.end:
            chunk_end = min(chunk_start + chunk_delta, job.end)
            print()
            print(
                "Chunk window: "
                f"{chunk_start.isoformat()} -> {chunk_end.isoformat()}"
            )

            expected_signatures = {
                build_chunk_signature(
                    dataset_name=job.name,
                    instrument_name=instrument.name,
                    chunk_start=chunk_start.isoformat(),
                    chunk_end=chunk_end.isoformat(),
                )
                for instrument in job.instruments
            }

            if expected_signatures.issubset(completed_signatures):
                print("Skipping fully logged chunk window.")
                _render_progress(
                    completed_count=_count_completed_signatures(
                        completed_signatures,
                        total_signatures,
                    ),
                    total_count=len(total_signatures),
                    started_at=started_at,
                )
                chunk_start = chunk_end
                continue

            batches = load_dukascopy_fx_ticks_for_window(
                instruments=job.instruments,
                start=chunk_start,
                end=chunk_end,
            )

            if not batches:
                print("No data returned for this chunk window. Skipping.")
                for signature in expected_signatures:
                    if signature not in completed_signatures:
                        append_completed_chunk_signature(signature)
                        completed_signatures.add(signature)
                _render_progress(
                    completed_count=_count_completed_signatures(
                        completed_signatures,
                        total_signatures,
                    ),
                    total_count=len(total_signatures),
                    started_at=started_at,
                )
                chunk_start = chunk_end
                sleep(CHUNK_PAUSE_SECONDS)
                continue

            returned_signatures: set[str] = set()

            for batch in batches:
                signature = build_chunk_signature(
                    dataset_name=job.name,
                    instrument_name=batch.instrument,
                    chunk_start=chunk_start.isoformat(),
                    chunk_end=chunk_end.isoformat(),
                )

                if signature in completed_signatures:
                    print(f"Skipping logged chunk: {batch.instrument}")
                    returned_signatures.add(signature)
                    continue

                output_path = write_tick_batch_to_parquet(
                    batch=batch,
                    output_root=job.output_root,
                    dataset_name=job.name,
                    chunk_start=chunk_start,
                    chunk_end=chunk_end,
                )
                append_completed_chunk_signature(signature)
                completed_signatures.add(signature)
                returned_signatures.add(signature)
                print(f"Wrote parquet: {output_path}")
                _render_progress(
                    completed_count=_count_completed_signatures(
                        completed_signatures,
                        total_signatures,
                    ),
                    total_count=len(total_signatures),
                    started_at=started_at,
                )
                sleep(INSTRUMENT_PAUSE_SECONDS)

            missing_signatures = expected_signatures - returned_signatures
            for signature in sorted(missing_signatures):
                if signature in completed_signatures:
                    continue
                append_completed_chunk_signature(signature)
                completed_signatures.add(signature)
                print(f"Logged no-data chunk: {signature}")
                _render_progress(
                    completed_count=_count_completed_signatures(
                        completed_signatures,
                        total_signatures,
                    ),
                    total_count=len(total_signatures),
                    started_at=started_at,
                )

            chunk_start = chunk_end
            sleep(CHUNK_PAUSE_SECONDS)

    print()


def _build_all_expected_signatures(jobs) -> set[str]:
    signatures: set[str] = set()

    for job in jobs:
        chunk_start = job.start
        chunk_delta = timedelta(days=job.chunk_days)

        while chunk_start < job.end:
            chunk_end = min(chunk_start + chunk_delta, job.end)

            for instrument in job.instruments:
                signatures.add(
                    build_chunk_signature(
                        dataset_name=job.name,
                        instrument_name=instrument.name,
                        chunk_start=chunk_start.isoformat(),
                        chunk_end=chunk_end.isoformat(),
                    )
                )

            chunk_start = chunk_end

    return signatures


def _count_completed_signatures(
    completed_signatures: set[str],
    total_signatures: set[str],
) -> int:
    return len(completed_signatures.intersection(total_signatures))


def _render_progress(
    completed_count: int,
    total_count: int,
    started_at: float,
) -> None:
    if total_count == 0:
        return

    fraction = completed_count / total_count
    bar_width = 28
    filled = int(bar_width * fraction)
    bar = "#" * filled + "-" * (bar_width - filled)

    elapsed_seconds = max(monotonic() - started_at, 0.0)

    if completed_count > 0 and completed_count < total_count:
        seconds_per_unit = elapsed_seconds / completed_count
        remaining_seconds = seconds_per_unit * (total_count - completed_count)
        eta = _format_duration(remaining_seconds)
    elif completed_count >= total_count:
        eta = "00:00:00"
    else:
        eta = "--:--:--"

    status = (
        f"[{bar}] {completed_count}/{total_count} "
        f"({fraction * 100:5.1f}%) ETA {eta}"
    )
    print(f"\r{status}", end="", flush=True)


def _format_duration(seconds: float) -> str:
    total_seconds = max(int(seconds), 0)
    hours, remainder = divmod(total_seconds, 3600)
    minutes, secs = divmod(remainder, 60)
    return f"{hours:02d}:{minutes:02d}:{secs:02d}"


if __name__ == "__main__":
    main()
