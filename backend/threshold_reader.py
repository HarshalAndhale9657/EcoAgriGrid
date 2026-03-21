from firebase_admin import db

def get_thresholds(node_id):

    ref = db.reference(
        f"hydroponics/{node_id}/thresholds"
    )

    data = ref.get()

    return data if data else {}