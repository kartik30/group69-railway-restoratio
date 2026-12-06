import sqlite3
from pathlib import Path

DB_PATH = Path("restoration.db")

def get_connection(db_path: Path = DB_PATH) -> sqlite3.Connection:
    conn = sqlite3.connect(db_path)
    conn.row_factory = sqlite3.Row
    return conn

def init_db(db_path: Path = DB_PATH) -> None:
    conn = get_connection(db_path)
    cur = conn.cursor()

    cur.executescript("""
    CREATE TABLE IF NOT EXISTS rolling_stock (
        asset_id TEXT PRIMARY KEY,
        name TEXT NOT NULL,
        era TEXT NOT NULL,
        current_stage TEXT NOT NULL
    );

    CREATE TABLE IF NOT EXISTS components (
        component_id TEXT PRIMARY KEY,
        asset_id TEXT NOT NULL,
        name TEXT NOT NULL,
        stage TEXT NOT NULL,
        FOREIGN KEY (asset_id) REFERENCES rolling_stock(asset_id)
    );

    CREATE TABLE IF NOT EXISTS inspection_findings (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        asset_id TEXT NOT NULL,
        component_name TEXT NOT NULL,
        check_type TEXT NOT NULL,
        result TEXT NOT NULL,
        inspector TEXT NOT NULL,
        recorded_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
    );

    CREATE TABLE IF NOT EXISTS historical_records (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        asset_id TEXT NOT NULL,
        record_type TEXT NOT NULL,
        notes TEXT NOT NULL,
        recorded_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
    );

    CREATE TABLE IF NOT EXISTS conversation_sessions (
        session_id TEXT PRIMARY KEY,
        active_asset_id TEXT,
        active_component TEXT,
        pending_intent TEXT,
        pending_slot TEXT
    );
    """)

    # Seed synthetic heritage railway data if empty
    cur.execute("SELECT COUNT(*) FROM rolling_stock")
    if cur.fetchone()[0] == 0:
        cur.executemany(
            "INSERT INTO rolling_stock VALUES (?, ?, ?, ?)",
            [
                ("WP-7200", "WP Class Steam Locomotive", "1947", "Structural Repair"),
                ("YG-3415", "YG Metre-Gauge Steam Engine", "1956", "Disassembly"),
            ],
        )
        cur.executemany(
            "INSERT INTO components VALUES (?, ?, ?, ?)",
            [
                ("COMP-01", "WP-7200", "Boiler Assembly", "Structural Repair"),
                ("COMP-02", "WP-7200", "Bogie Frame", "Structural Repair"),
                ("COMP-03", "YG-3415", "Wheelset", "Disassembly"),
            ],
        )
        cur.execute(
            "INSERT INTO inspection_findings (asset_id, component_name, check_type, result, inspector) VALUES (?, ?, ?, ?, ?)",
            ("WP-7200", "Boiler Assembly", "pressure_test", "PASSED (180 psi)", "R. Sharma"),
        )
        cur.execute(
            "INSERT INTO historical_records (asset_id, record_type, notes) VALUES (?, ?, ?)",
            ("WP-7200", "archival_blueprint", "Original 1947 Baldwin Locomotive Works drawing verified."),
        )

    conn.commit()
    conn.close()