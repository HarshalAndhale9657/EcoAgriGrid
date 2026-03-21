
import time

from firebase_admin import db

def calculate_nutrient_dose(delta_ec, tank_volume):

    calibration_factor = 120   # ml per EC per 100L
    dose = delta_ec * tank_volume * (calibration_factor / 100)

    return round(dose, 2)


def calculate_pump_duration(dose_ml, flow_rate):

    if flow_rate <= 0:
        return 0

    duration = dose_ml / flow_rate
    return round(duration, 2)


def execute_fan(node_id, state):

    db.reference(f"hydroponics/{node_id}/control/fan").update({
        "state": state,
        "timestamp": int(time.time())
    })


def execute_humidifier(node_id, state):

    db.reference(f"hydroponics/{node_id}/control/humidifier").update({
        "state": state,
        "timestamp": int(time.time())
    })


def execute_light(node_id, state):

    db.reference(f"hydroponics/{node_id}/control/grow_light").update({
        "state": state,
        "timestamp": int(time.time())
    })


def execute_circulation_pump(node_id, state):

    db.reference(f"hydroponics/{node_id}/control/circulation_pump").update({
        "state": state,
        "timestamp": int(time.time())
    })