from firebase_admin import db
import time

def execute_nutrient_pump(node_id, duration_sec, dose):

    ts = int(time.time())

    ref = db.reference(f"hydroponics/{node_id}/control")

    ref.update({
        "nutrient_pump": "ON",
        "nutrient_pump_duration": duration_sec,
        "dose_ml": dose,
        "command_timestamp": ts
    })


def execute_ph_pump(node_id, duration_sec):

    ts = int(time.time())

    ref = db.reference(f"hydroponics/{node_id}/control")

    ref.update({
        "ph_pump": "ON",
        "ph_pump_duration": duration_sec,
        "command_timestamp": ts
    })


def execute_circulation_mode(node_id, mode):

    ref = db.reference(f"hydroponics/{node_id}/control")

    ref.update({
        "circulation_mode": mode
    })