import httpx

API_URL = "http://127.0.0.1:8000/chat"

def run_cli():
    print("Group 69: Railway Heritage Restoration Coordinator (type 'exit' to quit)")
    session_id = "demo-session-1"
    while True:
        user_msg = input("\nYou: ").strip()
        if user_msg.lower() in {"exit", "quit"}:
            break
        try:
            resp = httpx.post(API_URL, json={"session_id": session_id, "message": user_msg}, timeout=5.0)
            data = resp.json()
            print(f"Bot [{data['action_status']}]: {data['reply']}")
        except Exception as exc:
            print(f"Bot [FAILED]: Backend unavailable ({exc}).")

if __name__ == "__main__":
    run_cli()