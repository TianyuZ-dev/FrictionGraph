from configparser import ConfigParser
from dataclasses import dataclass
from datetime import UTC, datetime
from pathlib import Path

from src.config.historical_config import INSTRUMENT_REGISTRY, InstrumentConfig


PARQUET_JOBS_CONFIG_PATH = Path("config/parquet_jobs.txt")


@dataclass(frozen=True)
class ParquetDatasetJob:
    name: str
    start: datetime
    end: datetime
    chunk_days: int
    output_root: Path
    instruments: list[InstrumentConfig]


def load_parquet_dataset_jobs(
    config_path: Path = PARQUET_JOBS_CONFIG_PATH,
) -> list[ParquetDatasetJob]:
    parser = ConfigParser()
    parser.read(config_path)

    jobs: list[ParquetDatasetJob] = []

    for section_name in parser.sections():
        if not section_name.startswith("dataset:"):
            continue

        dataset_name = section_name.removeprefix("dataset:")
        start = _parse_datetime(parser.get(section_name, "start"))
        end = _parse_datetime(parser.get(section_name, "end"))
        chunk_days = parser.getint(section_name, "chunk_days")
        output_root = Path(parser.get(section_name, "output_root"))
        instruments = _parse_instruments(parser.get(section_name, "instruments"))

        jobs.append(
            ParquetDatasetJob(
                name=dataset_name,
                start=start,
                end=end,
                chunk_days=chunk_days,
                output_root=output_root,
                instruments=instruments,
            )
        )

    return jobs


def get_parquet_dataset_job_by_name(
    name: str,
    config_path: Path = PARQUET_JOBS_CONFIG_PATH,
) -> ParquetDatasetJob:
    for job in load_parquet_dataset_jobs(config_path):
        if job.name == name:
            return job

    raise ValueError(f"Parquet dataset job not found: {name}")


def _parse_datetime(value: str) -> datetime:
    normalized = value.strip().replace("Z", "+00:00")
    parsed = datetime.fromisoformat(normalized)

    if parsed.tzinfo is None:
        return parsed.replace(tzinfo=UTC)

    return parsed


def _parse_instruments(value: str) -> list[InstrumentConfig]:
    instrument_names = [item.strip() for item in value.split(",") if item.strip()]
    instruments: list[InstrumentConfig] = []

    for name in instrument_names:
        if name not in INSTRUMENT_REGISTRY:
            raise ValueError(f"Unsupported instrument in parquet config: {name}")

        instruments.append(INSTRUMENT_REGISTRY[name])

    return instruments
