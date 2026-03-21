"""
Smart Scheduled Task Runner for EcoAgriGrid Hydroponics

Reads scheduled_tasks from Firebase and executes them at the right time
ONLY if sensor data confirms it is necessary. Safe, data-aware, and audited.

Firebase schema (hydroponics/{node_id}/scheduled_tasks/):
  morning_nutrient_dose:
    enabled: true
    time: "07:00"          # 24-hr HH:MM
    device: "nutrient_pump_A"
    action: "DOSE"
    duration_sec: 10
    check_sensor: "ec"     # sensor key to check before acting
    check_below_min: true  # true = act only when below min threshold
                           # false = act only when above max threshold

The runner checks the schedule every minute and fires tasks at the right time.
"""

import time
import threading
from datetime import datetime
from firebase_admin import db

from sensor_service import get_live_sensors
from threshold_reader import get_thresholds
from command_queue_writer import push_commands_to_firebase
from ai_log_writer import write_ai_log

# Prevent the same task from firing more than once per minute
_last_fired = {}


def _load_schedules(node_id):
    """Fetch all scheduled_tasks from Firebase."""
    try:
        ref = db.reference(f"hydroponics/{node_id}/scheduled_tasks")
        data = ref.get()
        return data if isinstance(data, dict) else {}
    except Exception as e:
        print(f"⚠️ Could not load scheduled tasks: {e}")
        return {}


def _sensor_check_passes(task, sensors, thresholds):
    """
    Returns True if the sensor condition justifies running the task.
    Returns True also when no sensor check is configured (unconditional).
    """
    sensor_key = task.get("check_sensor")  # e.g. "ec", "ph"
    if not sensor_key:
        return True  # No sensor guard — always run

    # Map simple names to Firebase sensor keys
    key_map = {
        "ec": "ec_sensor",
        "ph": "ph_sensor",
        "water_temp": "water_temp_sensor",
        "air_temp": "air_temp_sensor",
        "humidity": "humidity_sensor",
    }
    fb_key = key_map.get(sensor_key, sensor_key)

    sensor_entry = sensors.get(fb_key, {})
    current_val = sensor_entry.get("value")

    if current_val is None:
        print(f"⚠️ Scheduled task: sensor '{fb_key}' not available. Skipping.")
        return False

    t = thresholds.get(sensor_key, {})
    t_min = t.get("min", 0)
    t_max = t.get("max", 9999)

    check_below = task.get("check_below_min", True)

    if check_below:
        # Fire only if value is below minimum (needs a top-up)
        result = current_val < t_min
        verdict = f"{sensor_key}={current_val:.2f} < min={t_min}" if result else f"{sensor_key}={current_val:.2f} >= min={t_min} — skipping"
    else:
        # Fire only if value is above maximum (needs reduction)
        result = current_val > t_max
        verdict = f"{sensor_key}={current_val:.2f} > max={t_max}" if result else f"{sensor_key}={current_val:.2f} <= max={t_max} — skipping"

    print(f"  📊 Scheduled check: {verdict}")
    return result


def _run_scheduled_task(node_id, task_name, task):
    """Execute a single validated scheduled task."""
    device = task.get("device")
    action = task.get("action", "DOSE")
    duration = task.get("duration_sec", 5)

    command = {
        "action": action,
        "device": device,
        "duration_sec": duration,
        "priority": "NORMAL",
        "reasoning": f"Scheduled task '{task_name}' triggered after sensor check confirmed need."
    }

    # Read the current automation mode to honour ADVISORY / SEMI_AUTO
    try:
        mode_ref = db.reference(f"hydroponics/{node_id}/settings/automation_mode")
        mode = mode_ref.get() or "ADVISORY"
    except Exception:
        mode = "ADVISORY"

    print(f"⏰ Running scheduled task '{task_name}': {action} {device} (mode={mode})")
    write_ai_log(node_id, f"[SCHEDULED] '{task_name}': {action} {device} | reason: sensor check passed")
    push_commands_to_firebase(node_id, [command], mode)


def _tick(node_id):
    """Called every minute — checks which scheduled tasks should fire now."""
    now_str = datetime.now().strftime("%H:%M")  # e.g. "07:00"

    schedules = _load_schedules(node_id)
    if not schedules:
        return

    for task_name, task in schedules.items():
        if not task.get("enabled", False):
            continue

        scheduled_time = task.get("time", "")
        if scheduled_time != now_str:
            continue

        # Guard: don't fire twice in the same minute
        fire_key = f"{task_name}_{now_str}"
        if _last_fired.get(fire_key):
            continue
        _last_fired[fire_key] = True

        print(f"⏰ Scheduled task '{task_name}' time match at {now_str}")

        try:
            sensors = get_live_sensors(node_id) or {}
            thresholds = get_thresholds(node_id) or {}

            if _sensor_check_passes(task, sensors, thresholds):
                _run_scheduled_task(node_id, task_name, task)
            else:
                write_ai_log(
                    node_id,
                    f"[SCHEDULED] '{task_name}' skipped — sensor check passed optimal range."
                )
        except Exception as e:
            print(f"❌ Scheduled task '{task_name}' error: {e}")

    # Clean up old fire-guard keys (older than current minute)
    stale = [k for k in _last_fired if not k.endswith(now_str)]
    for k in stale:
        del _last_fired[k]


def start_task_scheduler(node_id):
    """
    Starts a background thread that ticks every 60 seconds,
    aligned to the start of the next minute for accuracy.
    """
    def loop():
        # Align to the next full minute boundary
        now = datetime.now()
        sleep_to_next_min = 60 - now.second
        time.sleep(sleep_to_next_min)

        while True:
            try:
                _tick(node_id)
            except Exception as e:
                print(f"⚠️ Task scheduler tick error: {e}")
            time.sleep(60)

    thread = threading.Thread(target=loop, daemon=True, name="TaskScheduler")
    thread.start()
    print("⏰ Smart Task Scheduler started.")
