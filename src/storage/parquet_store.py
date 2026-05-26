from datetime import datetime
from pathlib import Path

import pandas as pd

from src.data.fx_tick_batch import FxTickBatch


def write_tick_batch_to_parquet(
    batch: FxTickBatch,
    output_root: Path,
    dataset_name: str,
    chunk_start: datetime,
    chunk_end: datetime,
    source: str = "dukascopy",
) -> Path:
    instrument_slug = batch.instrument.replace("/", "_")
    chunk_date = chunk_start.strftime("%Y-%m-%d")
    partition_dir = (
        output_root
        / f"dataset={dataset_name}"
        / f"instrument={instrument_slug}"
        / f"year={chunk_start.strftime('%Y')}"
        / f"month={chunk_start.strftime('%m')}"
        / f"date={chunk_date}"
    )
    partition_dir.mkdir(parents=True, exist_ok=True)

    output_path = partition_dir / (
        f"{instrument_slug}_{chunk_start.strftime('%Y%m%dT%H%M%SZ')}"
        f"_{chunk_end.strftime('%Y%m%dT%H%M%SZ')}.parquet"
    )

    frame = batch.ticks.reset_index()
    first_column = frame.columns[0]
    frame = frame.rename(columns={first_column: "timestamp_utc"})
    frame["timestamp_utc"] = pd.to_datetime(frame["timestamp_utc"], utc=True)
    frame["source"] = source
    frame["instrument"] = batch.instrument
    frame["base"] = batch.base
    frame["quote"] = batch.quote
    frame["dataset_name"] = dataset_name
    frame["chunk_start_utc"] = chunk_start.isoformat()
    frame["chunk_end_utc"] = chunk_end.isoformat()

    frame = frame[
        [
            "source",
            "dataset_name",
            "instrument",
            "base",
            "quote",
            "timestamp_utc",
            "bidPrice",
            "askPrice",
            "chunk_start_utc",
            "chunk_end_utc",
        ]
    ]

    frame.to_parquet(output_path, index=False, compression="zstd")
    return output_path
