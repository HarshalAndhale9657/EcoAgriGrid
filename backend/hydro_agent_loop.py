import json
import os
import time
from firebase_admin import db

from sensor_service import get_live_sensors
from farm_config_reader import get_farm_config
from hardware_reader import get_hardware_config
from threshold_reader import get_thresholds
from control_settings_reader import get_control_settings
from ai_log_writer import write_ai_log

from ai_decision_engine import evaluate_with_gemini
from command_queue_writer import push_commands_to_firebase
from push_notifier import send_anomaly_notification

def get_safety_config(node_id):
    try:
        safety_ref = db.reference(f"hydroponics/{node_id}/safety")
        return safety_ref.get() or {}
    except:
        return {}

def _sync_dynamic_thresholds(node_id):
    """Reads crop type from registry and forces Firebase thresholds to match crop_profiles.json"""
    try:
        crop_name = db.reference(f"hydroponics/nodes/{node_id}/crop").get()
        if not crop_name: return

        profile_path = os.path.join(os.path.dirname(__file__), "crop_profiles.json")
        if not os.path.exists(profile_path): return
        
        with open(profile_path, "r") as f:
            profiles = json.load(f)

        if crop_name not in profiles: return

        optimal_thresholds = profiles[crop_name]
        thresh_ref = db.reference(f"hydroponics/{node_id}/thresholds")
        current_thresholds = thresh_ref.get()

        # If they don't match exactly, overwrite Firebase with the biologically optimal ones
        if current_thresholds != optimal_thresholds:
            thresh_ref.set(optimal_thresholds)
            print(f"🌱 Auto-synced biological thresholds for {crop_name} on {node_id}")
            write_ai_log(node_id, f"Auto-synced biological thresholds for {crop_name}.")
    except Exception as e:
        print(f"⚠️ Failed to sync dynamic thresholds: {e}")


def run_cycle(node_id):
    print("🔄 Hydro Agent Cycle Started")
    _sync_dynamic_thresholds(node_id)
    
    sensor = get_live_sensors(node_id)

    if not sensor:
        print("❌ No sensor data available from Firebase.")
        return "No sensor data"

    # -- LOG HISTORY -----------------------------------------------------
    try:
        current_time = int(time.time())
        history_ref = db.reference(f"hydroponics/{node_id}/sensor_history")
        
        # 1. Append
        snapshot = {
            "timestamp": current_time,
            "ph": sensor.get("ph_sensor", {}).get("value"),
            "ec": sensor.get("ec_sensor", {}).get("value"),
            "water_temp": sensor.get("water_temp_sensor", {}).get("value"),
            "air_temp": sensor.get("air_temp_sensor", {}).get("value"),
            "humidity": sensor.get("humidity_sensor", {}).get("value"),
        }
        history_ref.push(snapshot)
        
        # 2. Prune data older than 1 hour (3600 sec)
        cutoff = current_time - 3600
        old_records = history_ref.order_by_child("timestamp").end_at(cutoff).get()
        if old_records:
            for key in old_records.keys():
                history_ref.child(key).delete()
    except Exception as e:
        print(f"⚠️ Failed to log sensor history: {e}")
    # --------------------------------------------------------------------

    farm = get_farm_config(node_id) or {}
    hardware = get_hardware_config(node_id) or {}
    thresholds = get_thresholds(node_id) or {}
    settings = get_control_settings(node_id) or {}
    safety = get_safety_config(node_id) or {}
    
    mode = settings.get("automation_mode", "ADVISORY")

    if settings.get("emergency_stop", False) or safety.get("emergency_lock", False):
        write_ai_log(node_id, "Emergency stop active. Automation skipped.")
        print("🚨 Emergency Stop Active")
        return "Emergency Stop"

    # ==================================================
    # 🔍 LOCAL ANOMALY PRE-SCREENING
    # ==================================================
    anomaly_detected = False
    status_notes = []

    sensor_map = {
        "air_temp_sensor": ("air_temperature", "Air Temp"),
        "ec_sensor": ("ec", "EC"),
        "humidity_sensor": ("humidity", "Humidity"),
        "ph_sensor": ("ph", "pH"),
        "water_temp_sensor": ("water_temperature", "Water Temp")
    }

    for s_key, (t_key, label) in sensor_map.items():
        if s_key in sensor and t_key in thresholds:
            val = sensor[s_key].get("value")
            t_min = thresholds[t_key].get("min", 0)
            t_max = thresholds[t_key].get("max", 999)
            if val is not None:
                if val < t_min:
                    anomaly_detected = True
                    status_notes.append(f"{label} too low ({val} < {t_min}).")
                elif val > t_max:
                    anomaly_detected = True
                    status_notes.append(f"{label} too high ({val} > {t_max}).")

    if not anomaly_detected:
        print("✅ Pre-screen: All parameters optimal. Skipping Gemini API.")
        # Write a clean status node — NO log spam
        _write_system_status(node_id, "OPTIMAL", [], "")
        return "Optimal (Local)"

    print(f"⚠️ Anomaly Detected: {' '.join(status_notes)}")
    _write_system_status(node_id, "WARNING", status_notes, "")

    # Send push notification to registered devices (non-blocking)
    try:
        send_anomaly_notification(node_id, status_notes)
    except Exception as e:
        print(f"⚠️ Push notification error (non-critical): {e}")

    # ==================================================
    # 🧠 GEMINI AI DECISION ENGINE
    # ==================================================
    print("🧠 Pinging Gemini AI for analysis...")
    ai_response = evaluate_with_gemini(
        node_id=node_id,
        sensor=sensor,
        hardware=hardware,
        thresholds=thresholds,
        farm=farm,
        safety=safety,
        mode=mode
    )

    if not ai_response:
        print("❌ AI Engine returned empty or invalid response.")
        return "AI Error"

    status_summary = ai_response.get("status_summary", "Agent assessment complete.")
    commands = ai_response.get("commands", [])

    # Always log the AI's detailed status assessment
    write_ai_log(node_id, status_summary)

    if not commands:
        print(f"ℹ️ Assessment: {status_summary} (No commands generated)")
        return "No Commands"

    print(f"⚡ Gemini generated {len(commands)} commands.")

    # Update system_status with what the AI is about to do
    first_cmd = commands[0]
    last_action_str = f"{first_cmd.get('action')} {first_cmd.get('device')}"
    _write_system_status(node_id, "ACTION_TAKEN", status_notes, last_action_str)

    # ==================================================
    # 📤 PUSH DECISIONS TO FIREBASE
    # ==================================================
    push_commands_to_firebase(node_id, commands, mode)

    return "Commands Sent"


def _write_system_status(node_id, overall, active_issues, last_action):
    """Write a compact system health node — replaces noisy ai_logs for routine checks."""
    try:
        ref = db.reference(f"hydroponics/{node_id}/system_status")
        ref.set({
            "overall": overall,           # "OPTIMAL" | "WARNING" | "ACTION_TAKEN"
            "active_issues": active_issues,
            "last_action": last_action,
            "last_checked": int(time.time())
        })
    except Exception as e:
        print(f"⚠️ Could not write system_status: {e}")
