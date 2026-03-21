import time
from firebase_admin import db

def write_alert(node_id, issue, value):

    ts = int(time.time())

    ref = db.reference(f"hydroponics/{node_id}/alerts/{ts}")

    ref.set({
        "timestamp": ts,
        "type": issue,
        "value": value
    })