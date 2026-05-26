import sqlite3

def create_tables(connection: sqlite3.Connection) -> None:
    cursor = connection.cursor()

    cursor.execute("""
        CREATE TABLE IF NOT EXISTS fx_ticks (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            source TEXT NOT NULL,
            instrument TEXT NOT NULL,
            base TEXT NOT NULL,
            quote TEXT NOT NULL,
            timestamp_utc TEXT NOT NULL,
            bid REAL NOT NULL,
            ask REAL NOT NULL
        )
    """)

    cursor.execute("""
        CREATE TABLE IF NOT EXISTS fx_snapshots (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            snapshot_time_utc TEXT NOT NULL,
            source TEXT NOT NULL,
            instrument TEXT NOT NULL,
            base TEXT NOT NULL,
            quote TEXT NOT NULL,
            bid REAL NOT NULL,
            ask REAL NOT NULL
        )
    """)

    cursor.execute("""
        CREATE TABLE IF NOT EXISTS friction_cycles (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            snapshot_time_utc TEXT NOT NULL,
            path TEXT NOT NULL,
            score REAL NOT NULL,
            is_anomaly INTEGER NOT NULL,
            source TEXT NOT NULL
        )
    """)

    cursor.execute("""
        DELETE FROM fx_ticks
        WHERE id NOT IN (
            SELECT MIN(id)
            FROM fx_ticks
            GROUP BY source, instrument, timestamp_utc
        )
    """)

    cursor.execute("""
        CREATE INDEX IF NOT EXISTS idx_fx_ticks_timestamp
        ON fx_ticks (timestamp_utc)
    """)

    cursor.execute("""
        CREATE INDEX IF NOT EXISTS idx_fx_ticks_instrument_timestamp
        ON fx_ticks (instrument, timestamp_utc)
    """)

    cursor.execute("""
        CREATE UNIQUE INDEX IF NOT EXISTS idx_fx_ticks_unique
        ON fx_ticks (source, instrument, timestamp_utc)
    """)

    cursor.execute("""
        CREATE INDEX IF NOT EXISTS idx_fx_snapshots_time
        ON fx_snapshots (snapshot_time_utc)
    """)

    cursor.execute("""
        CREATE INDEX IF NOT EXISTS idx_friction_cycles_time
        ON friction_cycles (snapshot_time_utc)
    """)

    cursor.execute("""
        CREATE INDEX IF NOT EXISTS idx_friction_cycles_score
        ON friction_cycles (score)
    """)

    connection.commit()
