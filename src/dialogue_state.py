from pathlib import Path
from typing import Dict, Optional
from src.db import get_connection, DB_PATH

def get_session(session_id: str, db_path: Path = DB_PATH) -> Dict[str, Optional[str]]:
    conn = get_connection(db_path)
    row = conn.execute(
        "SELECT * FROM conversation_sessions WHERE session_id = ?", (session_id,)
    ).fetchone()
    conn.close()
    if row:
        return dict(row)
    return {
        "session_id": session_id,
        "active_asset_id": None,
        "active_component": None,
        "pending_intent": None,
        "pending_slot": None,
    }

def update_session(
    session_id: str,
    active_asset_id: Optional[str] = None,
    active_component: Optional[str] = None,
    pending_intent: Optional[str] = None,
    pending_slot: Optional[str] = None,
    db_path: Path = DB_PATH,
) -> None:
    conn = get_connection(db_path)
    conn.execute(
        """
        INSERT INTO conversation_sessions (session_id, active_asset_id, active_component, pending_intent, pending_slot)
        VALUES (?, ?, ?, ?, ?)
        ON CONFLICT(session_id) DO UPDATE SET
            active_asset_id = excluded.active_asset_id,
            active_component = excluded.active_component,
            pending_intent = excluded.pending_intent,
            pending_slot = excluded.pending_slot
        """,
        (session_id, active_asset_id, active_component, pending_intent, pending_slot),
    )
    conn.commit()
    conn.close()