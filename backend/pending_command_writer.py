from firebase_admin import db
import time

def create_pending_nutrient_command(node_id, dose, duration):

    ts = int(time.time())

    ref = db.reference(f"hydroponics/{node_id}/pending_commands")

    ref.child(f"cmd_{ts}").set({
        "type": "nutrient_dose",
        "dose_ml": dose,
        "duration_sec": duration,
        "status": "WAITING_CONFIRMATION",
        "created_at": ts
    })