from firebase_admin import db

def get_control_settings(node_id):

    ref = db.reference(f"hydroponics/{node_id}/settings")
    return ref.get() or {}