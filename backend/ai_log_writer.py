from firebase_admin import db
import time

# Keep logs for 48 hours only
LOG_TTL_SECONDS = 48 * 60 * 60

# Only prune every N writes to avoid excess Firebase reads
_write_counter = 0
PRUNE_EVERY_N = 50


def write_ai_log(node_id, message):
    global _write_counter

    ts = int(time.time())
    ref = db.reference(f"hydroponics/{node_id}/ai_logs/log_{ts}")
    ref.set({
        "timestamp": ts,
        "message": message
    })

    _write_counter += 1

    # Prune old logs every 10 writes to keep Firebase lean
    if _write_counter % PRUNE_EVERY_N == 0:
        _prune_old_logs(node_id, ts)


def _prune_old_logs(node_id, now_ts):
    """Delete ai_log entries older than LOG_TTL_SECONDS."""
    try:
        cutoff = now_ts - LOG_TTL_SECONDS
        log_ref = db.reference(f"hydroponics/{node_id}/ai_logs")

        # Fetch only keys older than cutoff
        old_logs = (
            log_ref
            .order_by_child("timestamp")
            .end_at(cutoff)
            .get()
        )

        if old_logs:
            for key in old_logs.keys():
                log_ref.child(key).delete()
            print(f"🧹 Pruned {len(old_logs)} old AI logs (older than 48hrs).")
    except Exception as e:
        print(f"⚠️ Log prune error (non-critical): {e}")