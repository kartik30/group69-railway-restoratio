import os
import pytest
from fastapi.testclient import TestClient
from src.main import app
from src.db import init_db, DB_PATH

@pytest.fixture(autouse=True)
def fresh_db():
    if DB_PATH.exists():
        os.remove(DB_PATH)
    init_db()
    yield

client = TestClient(app)

def test_scenario_1_status_inquiry():
    r = client.post("/chat", json={"session_id": "s1", "message": "What is the status of WP-7200?"})
    assert r.status_code == 200
    assert r.json()["action_status"] == "SUCCESS"
    assert "Structural Repair" in r.json()["reply"]

def test_scenario_2_stage_gate_blocked_missing_check():
    # WP-7200 is missing ultrasonic_axle_test
    r = client.post("/chat", json={"session_id": "s2", "message": "Advance stage for WP-7200"})
    assert r.json()["action_status"] == "FAILED"
    assert "BLOCKED" in r.json()["reply"]
    assert "ultrasonic_axle_test" in r.json()["reply"]

def test_scenario_3_multiturn_inspection_logging():
    # Turn 1 supplies asset ID and check type, but omits result
    r1 = client.post("/chat", json={"session_id": "s3", "message": "Log ultrasonic axle test for WP-7200"})
    assert r1.json()["action_status"] == "PENDING_APPROVAL"
    # Turn 2 omits WP-7200; bot must retain context from Turn 1
    r2 = client.post("/chat", json={"session_id": "s3", "message": "Passed, Inspector A. Nair"})
    assert r2.json()["action_status"] == "SUCCESS"
    assert "WP-7200" in r2.json()["reply"]
    assert "ultrasonic_axle_test" in r2.json()["reply"]

def test_scenario_4_stage_gate_advance_success():
    # Log missing check first, then advance
    client.post("/chat", json={"session_id": "s4", "message": "Log ultrasonic axle test passed for WP-7200 Inspector A. Nair"})
    r = client.post("/chat", json={"session_id": "s4", "message": "Complete stage for WP-7200"})
    assert r.json()["action_status"] == "SUCCESS"
    assert "Painting" in r.json()["reply"]

def test_scenario_5_add_historical_record():
    r = client.post("/chat", json={"session_id": "s5", "message": "Add historical provenance record for YG-3415 cast in 1956"})
    assert r.json()["action_status"] == "SUCCESS"
    assert "provenance_log" in r.json()["reply"]

def test_negative_1_unknown_asset_graceful_recovery():
    r = client.post("/chat", json={"session_id": "n1", "message": "Status of XX-9999"})
    assert r.status_code == 200
    assert r.json()["action_status"] == "FAILED"
    assert "does not exist" in r.json()["reply"]

def test_negative_2_unrecognized_input_and_simulated_action():
    r1 = client.post("/chat", json={"session_id": "n2", "message": "asdfghjkl 12345"})
    assert r1.json()["action_status"] == "FAILED"
    r2 = client.post("/chat", json={"session_id": "n2", "message": "Sync WP-7200 to archive"})
    assert r2.json()["action_status"] == "SIMULATED"