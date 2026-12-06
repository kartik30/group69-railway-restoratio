from pathlib import Path
from typing import Dict, Any
from src.db import get_connection, DB_PATH

STAGE_ORDER = ["Disassembly", "Structural Repair", "Painting", "Commissioning"]

# Mandatory prerequisites to leave each stage
STAGE_REQUIREMENTS = {
    "Disassembly": {
        "inspections": ["visual_survey"],
        "records": ["provenance_log"],
    },
    "Structural Repair": {
        "inspections": ["pressure_test", "ultrasonic_axle_test"],
        "records": ["archival_blueprint"],
    },
    "Painting": {
        "inspections": ["livery_match_check"],
        "records": ["paint_spec_record"],
    },
}

def attempt_stage_advance(asset_id: str, db_path: Path = DB_PATH) -> Dict[str, Any]:
    conn = get_connection(db_path)
    cur = conn.cursor()

    asset = cur.execute(
        "SELECT * FROM rolling_stock WHERE asset_id = ?", (asset_id,)
    ).fetchone()
    if not asset:
        conn.close()
        return {
            "action_status": "FAILED",
            "message": f"Asset '{asset_id}' not found in registry.",
            "missing_items": [],
        }

    current_stage = asset["current_stage"]
    if current_stage == STAGE_ORDER[-1]:
        conn.close()
        return {
            "action_status": "FAILED",
            "message": f"{asset_id} is already at final stage ({current_stage}).",
            "missing_items": [],
        }

    reqs = STAGE_REQUIREMENTS.get(current_stage, {"inspections": [], "records": []})

    passed_checks = {
        row["check_type"]
        for row in cur.execute(
            "SELECT check_type FROM inspection_findings WHERE asset_id = ? AND UPPER(result) LIKE 'PASS%'",
            (asset_id,),
        ).fetchall()
    }
    present_records = {
        row["record_type"]
        for row in cur.execute(
            "SELECT record_type FROM historical_records WHERE asset_id = ?",
            (asset_id,),
        ).fetchall()
    }

    missing = []
    for chk in reqs["inspections"]:
        if chk not in passed_checks:
            missing.append(f"Inspection: {chk}")
    for rec in reqs["records"]:
        if rec not in present_records:
            missing.append(f"Historical Record: {rec}")

    if missing:
        conn.close()
        return {
            "action_status": "FAILED",
            "message": f"Stage completion BLOCKED for {asset_id} ({current_stage}). Missing prerequisites: {', '.join(missing)}.",
            "missing_items": missing,
        }

    next_stage = STAGE_ORDER[STAGE_ORDER.index(current_stage) + 1]
    cur.execute(
        "UPDATE rolling_stock SET current_stage = ? WHERE asset_id = ?",
        (next_stage, asset_id),
    )
    conn.commit()
    conn.close()

    return {
        "action_status": "SUCCESS",
        "message": f"{asset_id} successfully advanced from '{current_stage}' to '{next_stage}'.",
        "missing_items": [],
    }