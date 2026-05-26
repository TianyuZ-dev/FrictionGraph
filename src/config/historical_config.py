from configparser import ConfigParser
from dataclasses import dataclass
from datetime import UTC, datetime
from pathlib import Path

from dukascopy_python.instruments import (
    INSTRUMENT_FX_CROSSES_CAD_CHF,
    INSTRUMENT_FX_CROSSES_CAD_JPY,
    INSTRUMENT_FX_CROSSES_CHF_JPY,
    INSTRUMENT_FX_CROSSES_CHF_SGD,
    INSTRUMENT_FX_CROSSES_EUR_CAD,
    INSTRUMENT_FX_CROSSES_EUR_CHF,
    INSTRUMENT_FX_CROSSES_EUR_JPY,
    INSTRUMENT_FX_CROSSES_EUR_SGD,
    INSTRUMENT_FX_CROSSES_SGD_JPY,
    INSTRUMENT_FX_CROSSES_USD_CNH,
    INSTRUMENT_FX_CROSSES_USD_SGD,
    INSTRUMENT_FX_METALS_XAU_USD,
    INSTRUMENT_FX_MAJORS_EUR_USD,
    INSTRUMENT_FX_MAJORS_USD_CAD,
    INSTRUMENT_FX_MAJORS_USD_CHF,
    INSTRUMENT_FX_MAJORS_USD_JPY,
)


@dataclass(frozen=True)
class InstrumentConfig:
    name: str
    dukascopy_instrument: str
    base: str
    quote: str


@dataclass(frozen=True)
class HistoricalWindowConfig:
    name: str
    category: str
    start: datetime
    end: datetime
    instruments: list[InstrumentConfig]


@dataclass(frozen=True)
class EventReplayConfig:
    name: str
    event_window_name: str
    anchor: datetime
    pre_hours: int
    post_hours: int
    step_seconds: int


CONFIG_PATH = Path("config/historical_windows.txt")
EVENT_REPLAY_CONFIG_PATH = Path("config/event_replay_config.txt")


INSTRUMENT_REGISTRY = {
    "EUR/USD": InstrumentConfig(
        name="EUR/USD",
        dukascopy_instrument=INSTRUMENT_FX_MAJORS_EUR_USD,
        base="EUR",
        quote="USD",
    ),
    "USD/JPY": InstrumentConfig(
        name="USD/JPY",
        dukascopy_instrument=INSTRUMENT_FX_MAJORS_USD_JPY,
        base="USD",
        quote="JPY",
    ),
    "EUR/JPY": InstrumentConfig(
        name="EUR/JPY",
        dukascopy_instrument=INSTRUMENT_FX_CROSSES_EUR_JPY,
        base="EUR",
        quote="JPY",
    ),
    "USD/CNH": InstrumentConfig(
        name="USD/CNH",
        dukascopy_instrument=INSTRUMENT_FX_CROSSES_USD_CNH,
        base="USD",
        quote="CNH",
    ),
    "USD/CAD": InstrumentConfig(
        name="USD/CAD",
        dukascopy_instrument=INSTRUMENT_FX_MAJORS_USD_CAD,
        base="USD",
        quote="CAD",
    ),
    "USD/SGD": InstrumentConfig(
        name="USD/SGD",
        dukascopy_instrument=INSTRUMENT_FX_CROSSES_USD_SGD,
        base="USD",
        quote="SGD",
    ),
    "USD/CHF": InstrumentConfig(
        name="USD/CHF",
        dukascopy_instrument=INSTRUMENT_FX_MAJORS_USD_CHF,
        base="USD",
        quote="CHF",
    ),
    "SGD/JPY": InstrumentConfig(
        name="SGD/JPY",
        dukascopy_instrument=INSTRUMENT_FX_CROSSES_SGD_JPY,
        base="SGD",
        quote="JPY",
    ),
    "CAD/CHF": InstrumentConfig(
        name="CAD/CHF",
        dukascopy_instrument=INSTRUMENT_FX_CROSSES_CAD_CHF,
        base="CAD",
        quote="CHF",
    ),
    "CAD/JPY": InstrumentConfig(
        name="CAD/JPY",
        dukascopy_instrument=INSTRUMENT_FX_CROSSES_CAD_JPY,
        base="CAD",
        quote="JPY",
    ),
    "CHF/JPY": InstrumentConfig(
        name="CHF/JPY",
        dukascopy_instrument=INSTRUMENT_FX_CROSSES_CHF_JPY,
        base="CHF",
        quote="JPY",
    ),
    "CHF/SGD": InstrumentConfig(
        name="CHF/SGD",
        dukascopy_instrument=INSTRUMENT_FX_CROSSES_CHF_SGD,
        base="CHF",
        quote="SGD",
    ),
    "EUR/CAD": InstrumentConfig(
        name="EUR/CAD",
        dukascopy_instrument=INSTRUMENT_FX_CROSSES_EUR_CAD,
        base="EUR",
        quote="CAD",
    ),
    "EUR/CHF": InstrumentConfig(
        name="EUR/CHF",
        dukascopy_instrument=INSTRUMENT_FX_CROSSES_EUR_CHF,
        base="EUR",
        quote="CHF",
    ),
    "EUR/SGD": InstrumentConfig(
        name="EUR/SGD",
        dukascopy_instrument=INSTRUMENT_FX_CROSSES_EUR_SGD,
        base="EUR",
        quote="SGD",
    ),
    "XAU/USD": InstrumentConfig(
        name="XAU/USD",
        dukascopy_instrument=INSTRUMENT_FX_METALS_XAU_USD,
        base="XAU",
        quote="USD",
    ),
}


def load_historical_windows(
    config_path: Path = CONFIG_PATH,
) -> list[HistoricalWindowConfig]:
    parser = ConfigParser()
    parser.read(config_path)

    windows: list[HistoricalWindowConfig] = []

    for section_name in parser.sections():
        if not section_name.startswith("window:"):
            continue

        window_name = section_name.removeprefix("window:")
        category = parser.get(section_name, "category")
        start = _parse_datetime(parser.get(section_name, "start"))
        end = _parse_datetime(parser.get(section_name, "end"))
        instruments = _parse_instruments(parser.get(section_name, "instruments"))

        windows.append(
            HistoricalWindowConfig(
                name=window_name,
                category=category,
                start=start,
                end=end,
                instruments=instruments,
            )
        )

    return windows


def load_baseline_windows(
    config_path: Path = CONFIG_PATH,
) -> list[HistoricalWindowConfig]:
    return [
        window
        for window in load_historical_windows(config_path)
        if window.category == "baseline"
    ]


def load_event_windows(
    config_path: Path = CONFIG_PATH,
) -> list[HistoricalWindowConfig]:
    return [
        window
        for window in load_historical_windows(config_path)
        if window.category == "event"
    ]


def get_event_window_by_name(
    name: str,
    config_path: Path = CONFIG_PATH,
) -> HistoricalWindowConfig:
    for window in load_event_windows(config_path):
        if window.name == name:
            return window

    raise ValueError(f"Event window not found in config: {name}")


def get_historical_window_by_name(
    name: str,
    config_path: Path = CONFIG_PATH,
) -> HistoricalWindowConfig:
    for window in load_historical_windows(config_path):
        if window.name == name:
            return window

    raise ValueError(f"Historical window not found in config: {name}")


def load_event_replay_configs(
    config_path: Path = EVENT_REPLAY_CONFIG_PATH,
) -> list[EventReplayConfig]:
    parser = ConfigParser()
    parser.read(config_path)

    configs: list[EventReplayConfig] = []

    for section_name in parser.sections():
        if not section_name.startswith("replay:"):
            continue

        replay_name = section_name.removeprefix("replay:")
        event_window_name = parser.get(section_name, "event_window_name")
        anchor = _parse_datetime(parser.get(section_name, "anchor"))
        pre_hours = parser.getint(section_name, "pre_hours")
        post_hours = parser.getint(section_name, "post_hours")
        step_seconds = parser.getint(section_name, "step_seconds")

        configs.append(
            EventReplayConfig(
                name=replay_name,
                event_window_name=event_window_name,
                anchor=anchor,
                pre_hours=pre_hours,
                post_hours=post_hours,
                step_seconds=step_seconds,
            )
        )

    return configs


def get_event_replay_config_by_name(
    name: str,
    config_path: Path = EVENT_REPLAY_CONFIG_PATH,
) -> EventReplayConfig:
    for config in load_event_replay_configs(config_path):
        if config.name == name:
            return config

    raise ValueError(f"Event replay config not found: {name}")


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
            raise ValueError(f"Unsupported instrument in config: {name}")

        instruments.append(INSTRUMENT_REGISTRY[name])

    return instruments
