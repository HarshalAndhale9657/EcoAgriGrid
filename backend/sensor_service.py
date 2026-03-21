import firebase_admin
from firebase_admin import db

def get_live_sensors(node_id):
    ref = db.reference(f"hydroponics/{node_id}/sensors")
    return ref.get()