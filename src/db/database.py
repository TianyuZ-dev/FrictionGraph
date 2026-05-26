import sqlite3
from pathlib import Path

from src.db.schema import create_tables

DATABASE_PATH = Path("data/friction_graph.db")

def get_connection() -> sqlite3.Connection:
    connection = sqlite3.connect(DATABASE_PATH)
    return connection

def initialize_database() -> None:
    connection = get_connection()
    create_tables(connection)
    connection.close()
