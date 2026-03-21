import time
from firebase_admin import db
from ai_log_writer import write_ai_log


def handle_safety(node_id, sensor, hardware, settings):

    # =========================
    # EMERGENCY STOP
    # =========================
    if settings.get("emergency_stop", False):

        db.reference(f"hydroponics/{node_id}/control").update({
            "nutrient_pump": {"state": "OFF"},
            "ph_pump": {"state": "OFF"},
            "circulation_pump": {"state": "OFF"},
            "grow_light": {"state": "OFF"},
            "fan": {"state": "OFF"},
            "humidifier": {"state": "OFF"}
        })

        write_ai_log(node_id, "🚨 Emergency Stop Activated — All devices OFF")

        return True

    # =========================
    # DRY RUN PROTECTION
    # =========================
    if sensor.get("water_sensor_connected") is False:

        db.reference(f"hydroponics/{node_id}/control").update({
            "nutrient_pump": {"state": "OFF"},
            "circulation_pump": {"state": "OFF"}
        })

        write_ai_log(node_id, "Dry Run Protection Activated — Tank empty")

    # =========================
    # SENSOR FAILURE
    # =========================
    if sensor.get("dht_connected") is False:

        db.reference(f"hydroponics/{node_id}/control/fan").update({"state": "OFF"})
        db.reference(f"hydroponics/{node_id}/control/humidifier").update({"state": "OFF"})

        write_ai_log(node_id, "Climate sensor failure — Climate automation stopped")

    # =========================
    # pH SENSOR ABSENT SAFETY
    # =========================
    if not hardware.get("ph_sensor_present", False):

        db.reference(f"hydroponics/{node_id}/control/ph_pump").update({"state": "OFF"})
        write_ai_log(node_id, "pH sensor not present — pH automation disabled")

    # =========================
    # PUMP OVERRUN PROTECTION
    # =========================
    control_meta = db.reference(
        f"hydroponics/{node_id}/control/command_meta"
    ).get()

    if control_meta:

        last_time = control_meta.get("last_command_time", 0)

        if time.time() - last_time > 120:

            db.reference(f"hydroponics/{node_id}/control/nutrient_pump").update({
                "state": "OFF"
            })

            write_ai_log(node_id, "Pump overrun protection triggered")

    return False