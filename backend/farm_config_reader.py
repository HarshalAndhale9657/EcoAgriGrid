from firebase_admin import db

def get_farm_config(node_id):
    ref = db.reference(f"hydroponics/{node_id}/system_info")
    return ref.get()