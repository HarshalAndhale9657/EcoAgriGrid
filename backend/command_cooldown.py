import time
from firebase_admin import db

COMMAND_COOLDOWN = 600   # 10 minutes


def can_execute_command(node_id):

    ref = db.reference(f"hydroponics/{node_id}/control/last_command_time")
    last = ref.get()

    now = int(time.time())

    if not last:
        return True

    if now - last > COMMAND_COOLDOWN:
        return True

    return False


def update_command_time(node_id):

    ref = db.reference(f"hydroponics/{node_id}/control")
    ref.update({
        "last_command_time": int(time.time())
    })