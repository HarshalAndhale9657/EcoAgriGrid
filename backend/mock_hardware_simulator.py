import os
import time
import threading
import firebase_admin
from firebase_admin import credentials, db
from dotenv import load_dotenv

# Initialize Firebase cleanly
load_dotenv()
cred_path = os.getenv("FIREBASE_CREDENTIALS_PATH", "ecoagrigrid-iot-firebase-adminsdk.json")

if not firebase_admin._apps:
    cred = credentials.Certificate(cred_path)
    # Get database URL from .env or default
    db_url = os.getenv("FIREBASE_DATABASE_URL", "https://ecoagrigrid-iot-default-rtdb.asia-southeast1.firebasedatabase.app/")
    firebase_admin.initialize_app(cred, {'databaseURL': db_url})
    print("✅ Firebase initialized in Mock Hardware Simulator.")

NODE_ID = "node_02"

def simulate_execution(cmd_id, cmd_data):
    device = cmd_data.get("device", "unknown_device")
    action = cmd_data.get("action", "UNKNOWN")
    duration = cmd_data.get("duration_sec", 3) # default to 3s if no duration
    
    print(f"[{cmd_id}] ⚡ Simulating {action} on {device} for {duration} seconds...")
    
    # Update command to IN_PROGRESS
    db.reference(f"hydroponics/{NODE_ID}/command_queue/{cmd_id}").update({
        "status": "IN_PROGRESS"
    })
    
    # Update device state to ON
    if action in ["TURN_ON", "DOSE"]:
        db.reference(f"hydroponics/{NODE_ID}/devices/{device}").update({
            "state": "ON"
        })
    elif action == "TURN_OFF":
        db.reference(f"hydroponics/{NODE_ID}/devices/{device}").update({
            "state": "OFF"
        })
    
    # Wait for duration (simulated hardware action)
    time.sleep(duration)
    
    # Update device state back to OFF automatically for DOSE
    if action == "DOSE":
        db.reference(f"hydroponics/{NODE_ID}/devices/{device}").update({
            "state": "OFF"
        })
        
    # Mark command as SUCCESS
    db.reference(f"hydroponics/{NODE_ID}/command_queue/{cmd_id}").update({
        "status": "SUCCESS",
        "executed_at": int(time.time()),
        "simulator_note": "Simulated by mock ESP32"
    })
    
    print(f"[{cmd_id}] ✅ Completed execution of {device}.")

def handle_new_command(event):
    if not event.data:
        return
        
    cmd_data = event.data
    
    # If the listener fires for the root node, it sends a dictionary of all commands
    if event.path == "/":
        if isinstance(cmd_data, dict):
            for cid, data in cmd_data.items():
                if isinstance(data, dict) and data.get("status") == "PENDING":
                    threading.Thread(target=simulate_execution, args=(cid, data)).start()
    else:
        # Fired for a specific child node change
        cmd_id = event.path.strip("/")
        # In case the event path is deeper than the command ID (e.g. /cmd_123/status)
        if "/" in cmd_id:
            cmd_id = cmd_id.split("/")[0]
            # Must refetch the full dict to be safe
            data = db.reference(f"hydroponics/{NODE_ID}/command_queue/{cmd_id}").get()
            if data and isinstance(data, dict) and data.get("status") == "PENDING":
                threading.Thread(target=simulate_execution, args=(cmd_id, data)).start()
        else:
            # Command was updated at its root (event.path == '/cmd_id')
            # But the 'data' only contains changed fields (e.g. {'status': 'PENDING'})
            # We must fetch the full dict to get the device, action, and duration
            if isinstance(cmd_data, dict) and cmd_data.get("status") == "PENDING":
                full_data = db.reference(f"hydroponics/{NODE_ID}/command_queue/{cmd_id}").get()
                if full_data and isinstance(full_data, dict):
                    threading.Thread(target=simulate_execution, args=(cmd_id, full_data)).start()

def main():
    print(f"🤖 Starting Mock Hardware Simulator for {NODE_ID}...")
    print("Listening for PENDING commands from the Frontend or AI...")
    
    queue_ref = db.reference(f"hydroponics/{NODE_ID}/command_queue")
    queue_ref.listen(handle_new_command)
    
    try:
        while True:
            time.sleep(1)
    except KeyboardInterrupt:
        print("\n🛑 Shutting down Mock Hardware Simulator.")

if __name__ == "__main__":
    main()
