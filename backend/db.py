import sqlite3
from pathlib import Path

DB_PATH = Path(__file__).resolve().parent / "traceability.db"


def get_connection():
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    return conn


def init_db():
    with get_connection() as conn:
        conn.execute(
            """
            CREATE TABLE IF NOT EXISTS scan_events (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                product_id TEXT NOT NULL,
                lot_id TEXT NOT NULL,
                station TEXT NOT NULL,
                status TEXT NOT NULL DEFAULT 'OK',
                timestamp TEXT NOT NULL
            )
            """
        )
        conn.execute(
            "CREATE INDEX IF NOT EXISTS idx_product_id ON scan_events(product_id)"
        )
        conn.execute(
            "CREATE INDEX IF NOT EXISTS idx_lot_id ON scan_events(lot_id)"
        )
        conn.commit()


if __name__ == "__main__":
    init_db()
    print(f"Adatbázis inicializálva: {DB_PATH}")