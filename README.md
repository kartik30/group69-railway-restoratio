# Group 69 — Railway Heritage Rolling-Stock Restoration Coordinator

**Course:** Conversational AI (`S1-26_AIMLCZG521`) — BITS Pilani WILP  
**Assessment:** Assignment 1 — Phase I: System Design and Core Implementation  
**Release Tag:** `assignment-1`

---

## 1. Project Purpose

The **Railway Heritage Rolling-Stock Restoration Coordinator** is a context-aware conversational AI assistant designed for heritage railway workshops, restoration engineers, workshop supervisors, and archivists. It tracks rolling-stock restoration components, work stages (`Disassembly` → `Structural Repair` → `Painting` → `Commissioning`), inspection findings, and historical provenance records in SQLite.

Its core domain rule is **deterministic stage-gate enforcement**: the system strictly blocks restoration-stage completion whenever mandatory inspections or historical records are missing, listing the exact missing prerequisites. Every backend action explicitly reports its execution status (`SUCCESS`, `FAILED`, `SIMULATED`, or `PENDING_APPROVAL`) so the assistant never falsely claims an operation succeeded.

---

## 2. System Architecture

The application follows a modular, layered request-response pipeline:

```text
User / CLI Client (src/client.py)
        │  POST /chat
        ▼
FastAPI Backend (src/main.py)
   ├──► NLU Parser (src/nlu.py) — Regex + prioritized intent/slot extraction
   ├──► Dialogue State Manager (src/dialogue_state.py) — Multi-turn session memory
   ├──► Stage-Gate Validator (src/stage_gate.py) — Deterministic prerequisite rules
   └──► SQLite Persistence (src/db.py → restoration.db) — 5 relational tables
```

### Repository Structure
```text
group69-railway-restoration/
├── src/
│   ├── __init__.py
│   ├── db.py                 # SQLite schema & synthetic heritage railway seed data
│   ├── stage_gate.py         # Deterministic stage-gate prerequisite validator
│   ├── nlu.py                # Intent classification & entity/slot extraction
│   ├── dialogue_state.py     # Multi-turn conversation session persistence
│   ├── main.py               # FastAPI endpoints (/chat, /assets, /health) & action statuses
│   └── client.py             # Interactive terminal CLI chat client
├── tests/
│   └── test_scenarios.py     # 5 functional scenarios + 2 negative/edge-case tests
├── docs/                     # Architecture & workflow diagrams
├── evidence/                 # Pytest logs, chat transcripts & BITS Prayogshala screenshots
├── report/                   # Phase I technical report (Group_69_A1_PhaseI_Report.pdf)
├── pytest.ini                # Pytest pythonpath configuration
├── requirements.txt          # Pinned Python dependencies
├── .env.example              # Safe environment variable template (no secrets)
├── README.md
├── CONTRIBUTIONS.md
└── STREAM_LINK.txt
```

---

## 3. Prerequisites

* **Python:** `3.12.0` (or Python 3.10+)
* **OS / Environment:** macOS, Linux, or BITS Prayogshala
* **External API Keys:** None required in Phase I (100% local, deterministic, and reproducible)

---

## 4. Setup and Installation

1. **Clone the repository:**
   ```bash
   git clone https://github.com/kartik30/group69-railway-restoratio.git
   cd group69-railway-restoratio
   ```

2. **Create and activate a virtual environment:**
   ```bash
   python3 -m venv venv
   source venv/bin/activate
   ```

3. **Install pinned dependencies:**
   ```bash
   pip install -r requirements.txt
   ```

4. **Configure environment variables (optional):**
   Copy `.env.example` to `.env` if customizing local settings (do not commit `.env` or real credentials):
   ```bash
   cp .env.example .env
   ```

---

## 5. Run Commands

### Start the FastAPI Backend Server (Terminal 1)
```bash
uvicorn src.main:app --reload
```
* Server runs at: `http://127.0.0.1:8000`
* Interactive Swagger API Docs: `http://127.0.0.1:8000/docs`
* Health Check: `GET http://127.0.0.1:8000/health`

### Run the Interactive CLI Chat Client (Terminal 2)
```bash
python3 src/client.py
```

---

## 6. Expected Input and Output

| Scenario | Sample User Input | Expected Bot Output & Status |
| :--- | :--- | :--- |
| **UC-1: Status Inquiry** | `What is the status of WP-7200?` | `Bot [SUCCESS]: WP-7200 (WP Class Steam Locomotive) is in stage 'Structural Repair'. Inspections: pressure_test (PASSED (180 psi)). Historical records: archival_blueprint.` |
| **UC-2: Blocked Stage Advance** | `Advance stage for WP-7200` | `Bot [FAILED]: Stage completion BLOCKED for WP-7200 (Structural Repair). Missing prerequisites: Inspection: ultrasonic_axle_test.` |
| **UC-3: Multi-Turn Logging** | **T1:** `Log ultrasonic axle test for WP-7200`<br>**T2:** `Passed, Inspector A. Nair` | **T1:** `Bot [PENDING_APPROVAL]: Recording ultrasonic_axle_test for WP-7200. Please confirm the result (PASSED/FAILED) and inspector name.`<br>**T2:** `Bot [SUCCESS]: Logged ultrasonic_axle_test as PASSED for WP-7200 (Inspector: A. Nair).` |
| **UC-4: Successful Stage Advance** | `Complete stage for WP-7200` | `Bot [SUCCESS]: WP-7200 successfully advanced from 'Structural Repair' to 'Painting'.` |
| **UC-5: Historical Record** | `Add historical provenance record for YG-3415 cast in 1956` | `Bot [SUCCESS]: Historical record (provenance_log) attached to YG-3415.` |
| **Negative: Unknown Asset** | `Status of XX-9999` | `Bot [FAILED]: Asset XX-9999 does not exist in the restoration registry.` |
| **Simulated External Action** | `Sync WP-7200 to archive` | `Bot [SIMULATED]: [SIMULATED] Synced WP-7200 restoration dossier to National Rail Archive (external API disabled in Phase I).` |

---

## 7. Running Automated Tests

Run the full `pytest` suite (5 functional scenarios, 1 multi-turn context-retention test, and 2 negative/edge-case tests):

```bash
pytest -v
```

**Expected Output:** `7 passed` (all tests execute against an isolated, freshly seeded SQLite database).

---

## 8. Current Limitations & Planned Phase II Extensions

### Phase I Limitations
* **Rule-Based NLU:** Phrasing outside the predefined regex and keyword dictionary defaults to `UNKNOWN`.
* **Plain-Text Records:** Historical records are stored as text notes without vector search or document citation.
* **Simulated External Sync:** External archive synchronization is mocked (`SIMULATED`) pending formal approval workflows.

### Planned Phase II Extensions
1. **Archival-Document RAG:** Retrieval over heritage locomotive manuals and blueprints with cited source passages.
2. **Component Genealogy:** Parent-child provenance tracking across donor locomotives and refurbishment cycles.
3. **Restoration Progress Analytics:** Fleet-level bottleneck and inspection pass-rate dashboards.
4. **Role-Based Approval Workflow:** Supervisor sign-off before high-risk stage transitions.

---

## 9. Team Ownership (Group 69)

| Member | Registration No. | Owned Module | Primary Files |
| :--- | :--- | :--- | :--- |
| **Karthik `[Last Name]`** (Coordinator) | `[Reg. No. 1]` | Database Schema & Stage-Gate Validator | `src/db.py`, `src/stage_gate.py` |
| **`[Member 2 Name]`** | `[Reg. No. 2]` | NLU Parser & Multi-Turn Dialogue State | `src/nlu.py`, `src/dialogue_state.py` |
| **`[Member 3 Name]`** | `[Reg. No. 3]` | FastAPI Backend & Action Statuses | `src/main.py` |
| **`[Member 4 Name]`** | `[Reg. No. 4]` | Interactive CLI Client, Pytest Suite & Evidence | `src/client.py`, `tests/test_scenarios.py`, `evidence/` |
