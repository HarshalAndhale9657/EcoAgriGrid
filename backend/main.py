import os
import sys
import time
import threading
import firebase_admin
from firebase_admin import credentials, db
from dotenv import load_dotenv

from scheduler import start_scheduler
from task_scheduler import start_task_scheduler
from api_server import run_api_server

def initialize_firebase():
    load_dotenv()
    cred_path = os.getenv("FIREBASE_CREDENTIALS_PATH", "ecoagrigrid-iot-firebase-adminsdk.json")
    if not firebase_admin._apps:
        cred = credentials.Certificate(cred_path)
        firebase_admin.initialize_app(cred, {
            'databaseURL': os.getenv("FIREBASE_DATABASE_URL", "https://ecoagrigrid-iot-default-rtdb.firebaseio.com/")
        })
        print("✅ Firebase initialized in standalone Microservice.")

def _get_registered_nodes():
    try:
        nodes_ref = db.reference("hydroponics/nodes")
        nodes_data = nodes_ref.get()
        if nodes_data:
            active_nodes = [node_id for node_id, data in nodes_data.items() if data.get("active", False)]
            if active_nodes:
                return active_nodes
        return ["node_02"]
    except Exception as e:
        print(f"⚠️ Could not fetch nodes, defaulting to node_02: {e}")
        return ["node_02"]

if __name__ == "__main__":
    print("🚀 Starting EcoAgriGrid AI Agent Microservice...")
    initialize_firebase()

    # ── Start the GPT-4o-mini chat API server in a background thread ──────────
    api_thread = threading.Thread(target=run_api_server, daemon=True)
    api_thread.start()

    node_ids = _get_registered_nodes()
    for nid in node_ids:
        start_scheduler(nid)
        start_task_scheduler(nid)
        print(f"🌿 Started AI agent and Smart Scheduler for node: {nid}")

    # Keep the main thread alive so the background scheduler threads don't exit
    try:
        while True:
            time.sleep(1)
    except KeyboardInterrupt:
        print("\n🛑 Shutting down AI Microservice.")
