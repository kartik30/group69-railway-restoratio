from fastapi import FastAPI
from pydantic import BaseModel, Field
from src.db import init_db, get_connection
from src.stage_gate import attempt_stage_advance
from src.nlu import parse_message
from src.dialogue_state import get_session, update_session

app = FastAPI(title="Group 69 - Railway Heritage Restoration Coordinator")

@app.on_event("startup")
def startup_event():
    init_db()

class ChatRequest(BaseModel):
    session_id: str = Field(..., min_length=1)
    message: str = Field(..., min_length=1)

class ChatResponse(BaseModel):
    session_id: str
    intent: str
    action_status: str  # SUCCESS | FAILED | SIMULATED | PENDING_APPROVAL
    reply: str
    active_asset_id: str | None = None

@app.get("/health")
def health_check():
    return {"status": "ok"}

@app.get("/assets")
def list_assets():
    conn = get_connection()
    rows = conn.execute("SELECT * FROM rolling_stock").fetchall()
    conn.close()
    return {"assets": [dict(r) for r in rows]}

@app.post("/chat", response_model=ChatResponse)
def chat_endpoint(req: ChatRequest):
    session = get_session(req.session_id)
    parsed = parse_message(req.message)

    # Multi-turn context inheritance
    asset_id = parsed["asset_id"] or session["active_asset_id"]
    intent = parsed["intent"]

    # If user is answering a clarification prompt from a previous turn
    if session["pending_intent"] == "LOG_INSPECTION" and (parsed["result"] or parsed["check_type"]):
        intent = "LOG_INSPECTION"

    if intent == "UNKNOWN":
        return ChatResponse(
            session_id=req.session_id,
            intent="UNKNOWN",
            action_status="FAILED",
            reply="I didn't understand that request. Try asking for asset status (e.g., 'Status of WP-7200'), logging an inspection, adding a historical record, or advancing a stage.",
            active_asset_id=asset_id,
        )

    if not asset_id:
        update_session(req.session_id, pending_intent=intent, pending_slot="asset_id")
        return ChatResponse(
            session_id=req.session_id,
            intent=intent,
            action_status="PENDING_APPROVAL",
            reply="Which rolling-stock asset ID are you referring to? (e.g., WP-7200 or YG-3415)",
            active_asset_id=None,
        )

    conn = get_connection()

    if intent == "GET_STATUS":
        asset = conn.execute("SELECT * FROM rolling_stock WHERE asset_id = ?", (asset_id,)).fetchone()
        if not asset:
            conn.close()
            return ChatResponse(
                session_id=req.session_id,
                intent=intent,
                action_status="FAILED",
                reply=f"Asset {asset_id} does not exist in the restoration registry.",
                active_asset_id=asset_id,
            )
        checks = conn.execute(
            "SELECT check_type, result FROM inspection_findings WHERE asset_id = ?", (asset_id,)
        ).fetchall()
        records = conn.execute(
            "SELECT record_type FROM historical_records WHERE asset_id = ?", (asset_id,)
        ).fetchall()
        conn.close()
        update_session(req.session_id, active_asset_id=asset_id)
        chk_str = ", ".join(f"{c['check_type']} ({c['result']})" for c in checks) or "None"
        rec_str = ", ".join(r["record_type"] for r in records) or "None"
        return ChatResponse(
            session_id=req.session_id,
            intent=intent,
            action_status="SUCCESS",
            reply=f"{asset_id} ({asset['name']}) is in stage '{asset['current_stage']}'. Inspections: {chk_str}. Historical records: {rec_str}.",
            active_asset_id=asset_id,
        )

    if intent == "LOG_INSPECTION":
        check_type = parsed["check_type"] or session["active_component"]
        if not check_type:
            conn.close()
            update_session(req.session_id, active_asset_id=asset_id, pending_intent="LOG_INSPECTION", pending_slot="check_type")
            return ChatResponse(
                session_id=req.session_id,
                intent=intent,
                action_status="PENDING_APPROVAL",
                reply=f"Got {asset_id}. Which inspection type are you logging (e.g., ultrasonic axle test, pressure test, visual survey) and did it pass or fail?",
                active_asset_id=asset_id,
            )
        if not parsed["result"]:
            conn.close()
            update_session(req.session_id, active_asset_id=asset_id, active_component=check_type, pending_intent="LOG_INSPECTION", pending_slot="result")
            return ChatResponse(
                session_id=req.session_id,
                intent=intent,
                action_status="PENDING_APPROVAL",
                reply=f"Recording {check_type} for {asset_id}. Please confirm the result (PASSED/FAILED) and inspector name.",
                active_asset_id=asset_id,
            )
        inspector = parsed["inspector"] or "Unassigned Inspector"
        conn.execute(
            "INSERT INTO inspection_findings (asset_id, component_name, check_type, result, inspector) VALUES (?, ?, ?, ?, ?)",
            (asset_id, "General", check_type, parsed["result"], inspector),
        )
        conn.commit()
        conn.close()
        update_session(req.session_id, active_asset_id=asset_id, active_component=None, pending_intent=None, pending_slot=None)
        return ChatResponse(
            session_id=req.session_id,
            intent=intent,
            action_status="SUCCESS",
            reply=f"Logged {check_type} as {parsed['result']} for {asset_id} (Inspector: {inspector}).",
            active_asset_id=asset_id,
        )

    if intent == "ADD_HISTORICAL_RECORD":
        rec_type = "archival_blueprint" if "blueprint" in req.message.lower() else "provenance_log"
        conn.execute(
            "INSERT INTO historical_records (asset_id, record_type, notes) VALUES (?, ?, ?)",
            (asset_id, rec_type, req.message),
        )
        conn.commit()
        conn.close()
        update_session(req.session_id, active_asset_id=asset_id)
        return ChatResponse(
            session_id=req.session_id,
            intent=intent,
            action_status="SUCCESS",
            reply=f"Historical record ({rec_type}) attached to {asset_id}.",
            active_asset_id=asset_id,
        )

    if intent == "ADVANCE_STAGE":
        conn.close()
        outcome = attempt_stage_advance(asset_id)
        update_session(req.session_id, active_asset_id=asset_id)
        return ChatResponse(
            session_id=req.session_id,
            intent=intent,
            action_status=outcome["action_status"],
            reply=outcome["message"],
            active_asset_id=asset_id,
        )

    if intent == "SIMULATE_ARCHIVE_SYNC":
        conn.close()
        return ChatResponse(
            session_id=req.session_id,
            intent=intent,
            action_status="SIMULATED",
            reply=f"[SIMULATED] Synced {asset_id} restoration dossier to National Rail Archive (external API disabled in Phase I).",
            active_asset_id=asset_id,
        )