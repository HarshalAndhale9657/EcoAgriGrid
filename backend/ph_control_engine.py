from firebase_admin import db
from ai_log_writer import write_ai_log
from command_executor import execute_ph_pump
from cooldown_manager import is_in_cooldown
import time


def handle_ph_control(node_id, sensor, thresholds, farm, hardware, mode):

    if not hardware.get("ph_sensor_present", False):
        write_ai_log(node_id, "pH sensor not present → skipping pH control")
        return

    if not hardware.get("ph_pump_present", False):
        write_ai_log(node_id, "pH pump not present → skipping pH control")
        return

    current_ph = sensor["ph"]

    ph_min = thresholds["ph"]["min"]
    ph_max = thresholds["ph"]["max"]

    target_mid = (ph_min + ph_max) / 2

    issue = None

    if current_ph > ph_max:
        issue = "PH_HIGH"
        pump_type = "acid"

    elif current_ph < ph_min:
        issue = "PH_LOW"
        pump_type = "base"

    else:
        return

    if is_in_cooldown(node_id, issue):
        write_ai_log(node_id, f"{issue} cooldown active")
        return

    deviation = abs(current_ph - target_mid)

    tank_volume = farm.get("tank_volume", 100)

    correction_factor = 0.6

    calculated_dose = deviation * tank_volume * correction_factor

    max_step = tank_volume * 0.3

    final_dose = min(calculated_dose, max_step)

    flow_rate = hardware.get("ph_pump_flow_ml_per_sec", 15)

    duration = round(final_dose / flow_rate, 2)

    write_ai_log(
        node_id,
        f"{issue} detected. Step dose {round(final_dose,2)} ml "
        f"({duration} sec {pump_type} dosing)"
    )

    if mode == "AUTO":

        execute_ph_pump(node_id, duration, pump_type)

        write_ai_log(
            node_id,
            f"AUTO pH dosing executed: {final_dose} ml for {duration} sec"
        )

    elif mode == "SEMI_AUTO":

        cmd_ref = db.reference(
            f"hydroponics/{node_id}/pending_commands"
        )

        cmd_id = f"cmd_{int(time.time())}"

        cmd_ref.child(cmd_id).set({
            "type": "ph_dose",
            "pump_type": pump_type,
            "dose_ml": final_dose,
            "duration_sec": duration,
            "status": "WAITING_CONFIRMATION",
            "created_at": int(time.time())
        })

        write_ai_log(
            node_id,
            f"SEMI_AUTO pH pending command created: "
            f"{final_dose} ml ({duration} sec)"
        )

    elif mode == "ADVISORY":

        write_ai_log(
            node_id,
            f"ADVISORY: Add approx {final_dose} ml "
            f"{pump_type} solution"
        )