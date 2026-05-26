import sqlite3
from datetime import datetime

import pandas as pd

from src.data.market_record import MarketRecord

def insert_fx_ticks(
        connection: sqlite3.Connection,
        df: pd.DataFrame,
        source: str,
        instrument: str,
        base: str,
        quote: str,
) -> None:
    cursor = connection.cursor()
    rows = []

    for timestamp, row in df.iterrows():
        rows.append((
            source,
            instrument,
            base,
            quote,
            timestamp.isoformat(),
            float(row["bidPrice"]),
            float(row["askPrice"]),
        ))

    cursor.executemany("""
        INSERT OR IGNORE INTO fx_ticks (
            source,
            instrument,
            base,
            quote,
            timestamp_utc,
            bid,
            ask
        )
        VALUES (?, ?, ?, ?, ?, ?, ?)
    """, rows)

    connection.commit()


def count_fx_ticks(connection: sqlite3.Connection) -> int:
    cursor = connection.cursor()

    cursor.execute("""
        SELECT COUNT(*)
        FROM fx_ticks
    """)

    row = cursor.fetchone()
    return int(row[0])


def count_fx_ticks_by_instrument(
    connection: sqlite3.Connection,
) -> list[tuple[str, int]]:
    cursor = connection.cursor()

    cursor.execute("""
        SELECT instrument, COUNT(*)
        FROM fx_ticks
        GROUP BY instrument
        ORDER BY instrument
    """)

    rows = cursor.fetchall()
    return [(str(instrument), int(count)) for instrument, count in rows]


def get_latest_tick_before_time(
    connection: sqlite3.Connection,
    instrument: str,
    analysis_time: datetime,
) -> MarketRecord | None:
    cursor = connection.cursor()

    cursor.execute(
        """
        SELECT base, quote, bid, ask, timestamp_utc, source
        FROM fx_ticks
        WHERE instrument = ?
          AND timestamp_utc <= ?
        ORDER BY timestamp_utc DESC
        LIMIT 1
        """,
        (instrument, analysis_time.isoformat()),
    )

    row = cursor.fetchone()

    if row is None:
        return None

    base, quote, bid, ask, timestamp_utc, source = row

    return MarketRecord(
        base=str(base),
        quote=str(quote),
        bid=float(bid),
        ask=float(ask),
        timestamp=datetime.fromisoformat(str(timestamp_utc)),
        source=str(source),
    )


def get_latest_ticks_before_time(
    connection: sqlite3.Connection,
    instruments: list[str],
    analysis_time: datetime,
) -> list[MarketRecord]:
    records: list[MarketRecord] = []

    for instrument in instruments:
        record = get_latest_tick_before_time(
            connection=connection,
            instrument=instrument,
            analysis_time=analysis_time,
        )

        if record is not None:
            records.append(record)

    return records
