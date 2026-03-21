"""
EcoAgriGrid Push Notifier — push_notifier.py

Reads FCM tokens from Firebase and sends push notifications to all
registered devices using Firebase Admin SDK (no extra dependencies needed).

Firebase stores tokens at: hydroponics/{node_id}/push_tokens/
"""

import time
from firebase_admin import db, messaging


def _get_all_tokens(node_id):
    """Fetch all registered FCM tokens from Firebase."""
    try:
        ref = db.reference(f"hydroponics/{node_id}/push_tokens")
        data = ref.get()
        if not data or not isinstance(data, dict):
            return []
        return [entry["token"] for entry in data.values() if "token" in entry]
    except Exception as e:
        print(f"⚠️ Could not fetch FCM tokens: {e}")
        return []


def send_anomaly_notification(node_id, issues, last_action=""):
    """
    Send a push notification to all registered devices.

    Args:
        node_id:     e.g. "node_02"
        issues:      list of issue strings, e.g. ["EC too high (3 > 2.7)"]
        last_action: what the AI did, e.g. "DOSE fresh_water_pump"
    """
    tokens = _get_all_tokens(node_id)
    if not tokens:
        return  # No registered devices — silently skip

    issue_text = ", ".join(issues) if issues else "Anomaly detected"
    body = f"⚠️ {issue_text}"
    if last_action:
        body += f" → Action: {last_action}"

    notification = messaging.Notification(
        title="🌱 EcoAgriGrid Alert",
        body=body
    )
    data_payload = {
        "node_id": node_id,
        "timestamp": str(int(time.time())),
        "url": "/hydroponics.html",
        "critical": "true" if len(issues) > 1 else "false"
    }

    # Send to each token individually so invalid tokens can be cleaned up
    cleaned = 0
    for token in tokens:
        try:
            msg = messaging.Message(
                notification=notification,
                data=data_payload,
                token=token
            )
            messaging.send(msg)
            print(f"📲 Push notification sent to device.")
        except messaging.UnregisteredError:
            # Token is stale — remove from Firebase
            _remove_stale_token(node_id, token)
            cleaned += 1
        except Exception as e:
            print(f"⚠️ Push send error: {e}")

    if cleaned:
        print(f"🧹 Removed {cleaned} stale FCM token(s).")


def _remove_stale_token(node_id, token):
    """Delete a stale / unregistered FCM token from Firebase."""
    try:
        ref = db.reference(f"hydroponics/{node_id}/push_tokens")
        all_tokens = ref.get() or {}
        for key, val in all_tokens.items():
            if val.get("token") == token:
                ref.child(key).delete()
                break
    except Exception as e:
        print(f"⚠️ Could not remove stale token: {e}")
