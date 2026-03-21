import time
from firebase_admin import db

COOLDOWN_SECONDS = 300   # 5 minutes


def is_in_cooldown(node_id, issue_type):

    ref = db.reference(f"hydroponics/{node_id}/alerts")

    alerts = ref.get()

    if not alerts:
        return False

    now = int(time.time())

    for key in alerts:
        alert = alerts[key]
        if alert["type"] == issue_type:
            if now - alert["timestamp"] < COOLDOWN_SECONDS:
                return True

    return False