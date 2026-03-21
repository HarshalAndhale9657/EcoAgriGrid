import time
from firebase_admin import db
from ai_log_writer import write_ai_log


def handle_irrigation_agent(node_id, sensor, hardware, settings):

    circulation_mode = hardware.get("circulation_mode", "CONTINUOUS")

    water_temp = sensor.get("temperature_water", 25)

    now = int(time.time())

    control_ref = db.reference(f"hydroponics/{node_id}/control/circulation_pump")
    control = control_ref.get() or {}

    last_switch = control.get("last_switch_time", now)
    state = control.get("state", "OFF")

    # =========================
    # HEAT PROTECTION MODE
    # =========================
    if water_temp >= 28:

        control_ref.update({
            "state": "ON",
            "mode": "FORCED_COOLING",
            "last_switch_time": now
        })

        write_ai_log(node_id, "Water temp high → Forced circulation cooling")

        return

    # =========================
    # CONTINUOUS MODE
    # =========================
    if circulation_mode == "CONTINUOUS":

        control_ref.update({
            "state": "ON",
            "mode": "CONTINUOUS",
            "last_switch_time": now
        })

        return

    # =========================
    # INTELLIGENT INTERVAL MODE
    # =========================
    if circulation_mode == "INTERVAL":

        ON_TIME = hardware.get("interval_on_sec", 600)
        OFF_TIME = hardware.get("interval_off_sec", 300)

        if state == "ON" and now - last_switch >= ON_TIME:

            control_ref.update({
                "state": "OFF",
                "mode": "INTERVAL",
                "last_switch_time": now
            })

            write_ai_log(node_id, "Circulation interval OFF cycle")

        elif state == "OFF" and now - last_switch >= OFF_TIME:

            control_ref.update({
                "state": "ON",
                "mode": "INTERVAL",
                "last_switch_time": now
            })

            write_ai_log(node_id, "Circulation interval ON cycle")

    # =========================
    # NIGHT ENERGY MODE
    # =========================
    hour = time.localtime().tm_hour

    if 0 <= hour <= 5:

        if circulation_mode == "CONTINUOUS":

            control_ref.update({
                "state": "OFF",
                "mode": "NIGHT_IDLE",
                "last_switch_time": now
            })

            write_ai_log(node_id, "Night mode → circulation reduced")