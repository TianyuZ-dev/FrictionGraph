from time import sleep

from src.config.historical_config import load_historical_windows
from src.data.dukascopy_loader import load_dukascopy_fx_ticks_for_window
from src.db.database import get_connection, initialize_database
from src.db.ingest_log import (
    append_completed_window,
    is_window_already_completed,
    load_completed_window_signatures,
)
from src.db.repository import count_fx_ticks, count_fx_ticks_by_instrument, insert_fx_ticks


INSTRUMENT_PAUSE_SECONDS = 1.0
WINDOW_PAUSE_SECONDS = 3.0


def main() -> None:
    initialize_database()
    connection = get_connection()

    windows = load_historical_windows()
    completed_signatures = load_completed_window_signatures()

    for window in windows:
        if is_window_already_completed(window, completed_signatures):
            print(f"Skipping window already in log: {window.name}")
            continue

        print(f"Ingesting window: {window.name}")
        print(f"Category: {window.category}")
        print(f"Time range: {window.start.isoformat()} -> {window.end.isoformat()}")

        batches = load_dukascopy_fx_ticks_for_window(
            instruments=window.instruments,
            start=window.start,
            end=window.end,
        )

        for batch in batches:
            insert_fx_ticks(
                connection=connection,
                df=batch.ticks,
                source="dukascopy",
                instrument=batch.instrument,
                base=batch.base,
                quote=batch.quote,
            )
            sleep(INSTRUMENT_PAUSE_SECONDS)

        append_completed_window(window)
        completed_signatures = load_completed_window_signatures()
        print(f"Completed and logged: {window.name}")
        sleep(WINDOW_PAUSE_SECONDS)

    print(f"Total fx_ticks rows: {count_fx_ticks(connection)}")

    for instrument, count in count_fx_ticks_by_instrument(connection):
        print(f"{instrument}: {count}")

    connection.close()


if __name__ == "__main__":
    main()
