from firebase_admin import db

def get_hardware_config(node_id):

    ref = db.reference(f"hydroponics/{node_id}/devices")
    return ref.get()